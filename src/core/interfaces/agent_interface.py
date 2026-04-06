"""Agent interface protocol definition."""

from typing import Protocol

from src.domain.state.project_estimation_state import ProjectEstimationState


class AgentInterface(Protocol):
    """
    Protocol defining the interface that all agents must implement.
    
    This is a structural protocol (duck typing) - classes don't need to
    explicitly inherit from it, they just need to implement these methods.
    """

    @property
    def name(self) -> str:
        """Return the unique name identifier for this agent."""
        ...

    async def execute(self, state: ProjectEstimationState) -> ProjectEstimationState:
        """
        Execute the agent's logic on the current state.
        
        Args:
            state: Current project estimation state
            
        Returns:
            Updated project estimation state
            
        Raises:
            AgentExecutionError: If execution fails
            AgentValidationError: If input validation fails
        """
        ...

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """
        Validate that the input state has all required sections for this agent.
        
        Args:
            state: Current project estimation state
            
        Returns:
            True if validation passes
            
        Raises:
            AgentValidationError: If validation fails with details
        """
        ...
