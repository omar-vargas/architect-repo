"""LangGraph state definition."""

from typing import Optional

from typing_extensions import TypedDict

from src.domain.state.project_estimation_state import ProjectEstimationState


class GraphState(TypedDict, total=False):
    """
    LangGraph state wrapping ProjectEstimationState with control fields.
    
    This TypedDict is used by LangGraph for state management and node transitions.
    It wraps the Pydantic domain state plus adds orchestration control fields.
    """

    # Core estimation state
    estimation_state: ProjectEstimationState

    # Control fields for orchestration
    current_phase: str
    retry_count: int
    error_message: Optional[str]
    validation_passed: bool
    
    # User input (for initialization)
    project_query: Optional[str]
    estimation_id: Optional[str]
    
    # POC endpoint specific fields
    raw_process_input: Optional[dict]
    exclude_process_ids: Optional[list[str]]