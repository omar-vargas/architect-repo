"""Conditional edge routing logic for LangGraph workflow."""

import logging
from typing import Literal

from src.orchestration.graph_state import GraphState


logger = logging.getLogger(__name__)

# Reintentos máximos tras validate_context antes de forzar avance (evita bucles infinitos).
_MAX_CONTEXT_VALIDATION_RETRIES = 2


def route_validation(
    state: GraphState,
) -> Literal["pass", "fail"]:
    """
    Route based on validation result.
    
    Args:
        state: Current graph state
        
    Returns:
        "pass" if validation passed, "fail" otherwise
    """
    if state.get("validation_passed", False):
        logger.info("Validation routing: PASS")
        return "pass"
    else:
        logger.info("Validation routing: FAIL")
        return "fail"


def route_retry(
    state: GraphState,
    max_retries: int = 2,
) -> Literal["retry", "continue"]:
    """
    Route based on retry count.
    
    Args:
        state: Current graph state
        max_retries: Maximum number of retries allowed
        
    Returns:
        "retry" if under retry limit, "continue" otherwise
    """
    retry_count = state.get("retry_count", 0)
    
    if retry_count < max_retries:
        logger.info(f"Retry routing: RETRY (attempt {retry_count + 1}/{max_retries})")
        state["retry_count"] = retry_count + 1
        return "retry"
    else:
        logger.info(f"Retry routing: CONTINUE (max retries {max_retries} reached)")
        state["retry_count"] = 0  # Reset for next section
        return "continue"


def route_completion_check(
    state: GraphState,
) -> Literal["complete", "incomplete"]:
    """
    Route based on whether all sections are complete.
    
    Args:
        state: Current graph state
        
    Returns:
        "complete" if all sections present, "incomplete" otherwise
    """
    estimation_state = state["estimation_state"]
    
    if estimation_state.is_complete():
        logger.info("Completion check: COMPLETE")
        return "complete"
    else:
        missing = estimation_state.get_missing_sections()
        logger.info(f"Completion check: INCOMPLETE (missing: {missing})")
        return "incomplete"


def route_context_validation(state: GraphState) -> Literal["pass", "retry"]:
    """Tras validate_context: reintenta process_context o continúa a solution_classification."""
    if state.get("validation_passed", False):
        return "pass"
    retry_count = state.get("retry_count", 0)
    if retry_count < _MAX_CONTEXT_VALIDATION_RETRIES:
        state["retry_count"] = retry_count + 1
        logger.info(
            "Context validation failed, retrying (attempt %s/%s)",
            retry_count + 1,
            _MAX_CONTEXT_VALIDATION_RETRIES,
        )
        return "retry"
    logger.warning(
        "Context validation failed after %s retries, proceeding anyway",
        _MAX_CONTEXT_VALIDATION_RETRIES,
    )
    state["retry_count"] = 0
    state["validation_passed"] = True
    return "pass"


def route_final_validation(state: GraphState) -> Literal["pass"]:
    """
    Tras validate_all: no reintenta agentes (evita bucles); siempre avanza a excel_aggregator.
    """
    if state.get("validation_passed", False):
        logger.info("Final validation passed - proceeding to excel aggregator")
    else:
        missing = state.get("error_message", "unknown sections")
        logger.warning(
            "Final validation failed (%s), proceeding anyway to avoid infinite loop",
            missing,
        )
        state["validation_passed"] = True
    return "pass"


def route_after_initialize(state: GraphState) -> Literal["fase0", "skip_fase0"]:
    """Tras initialize: Fase 0 (estructuración) solo si hay texto preventa suficiente."""
    est = state.get("estimation_state")
    if est is None:
        return "skip_fase0"
    raw = (est.raw_preventa_input or "").strip()
    if len(raw) >= 50:
        return "fase0"
    return "skip_fase0"
