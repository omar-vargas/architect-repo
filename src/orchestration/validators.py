"""Validation gate nodes for LangGraph workflow."""

import logging
from typing import Any

from src.orchestration.graph_state import GraphState


logger = logging.getLogger(__name__)


def validate_project_context(state: GraphState) -> GraphState:
    """
    Validate that project context section is complete and valid.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated state with validation_passed flag
    """
    estimation_state = state["estimation_state"]
    
    validation_passed = False
    error_message = None
    
    if estimation_state.project_context is None:
        error_message = "Project context is missing"
    elif not estimation_state.project_context.project_name:
        error_message = "Project name is required"
    elif not estimation_state.project_context.client_name:
        error_message = "Client name is required"
    else:
        validation_passed = True
        logger.info("Project context validation passed")
    
    state["validation_passed"] = validation_passed
    if error_message:
        state["error_message"] = error_message
        logger.warning(f"Project context validation failed: {error_message}")
    
    return state


def validate_all_sections(state: GraphState) -> GraphState:
    """
    Validate that all required sections are complete.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated state with validation_passed flag
    """
    estimation_state = state["estimation_state"]
    
    missing_sections = estimation_state.get_missing_sections()
    
    if missing_sections:
        state["validation_passed"] = False
        state["error_message"] = f"Missing sections: {', '.join(missing_sections)}"
        logger.warning(f"Complete validation failed. Missing: {missing_sections}")
    else:
        state["validation_passed"] = True
        state["error_message"] = None
        logger.info("Complete validation passed - all sections present")
    
    return state


def check_confidence_threshold(state: GraphState, threshold: float = 0.6) -> GraphState:
    """
    Check if overall confidence score meets threshold.
    
    Args:
        state: Current graph state
        threshold: Minimum confidence threshold
        
    Returns:
        Updated state with validation flag
    """
    estimation_state = state["estimation_state"]
    confidence = estimation_state.confidence_scores.overall
    
    if confidence >= threshold:
        state["validation_passed"] = True
        logger.info(f"Confidence check passed: {confidence:.2f} >= {threshold:.2f}")
    else:
        state["validation_passed"] = False
        state["error_message"] = f"Low confidence: {confidence:.2f} < {threshold:.2f}"
        logger.warning(f"Confidence check failed: {confidence:.2f} < {threshold:.2f}")
    
    return state
