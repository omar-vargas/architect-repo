"""Tests for BaseAgent abstract class."""

import pytest
from unittest.mock import AsyncMock

from src.agents.base_agent import BaseAgent
from src.core.exceptions import AgentExecutionError, AgentValidationError
from src.domain.state.project_estimation_state import ProjectEstimationState


class ConcreteTestAgent(BaseAgent):
    """Concrete agent implementation for testing."""
    
    @property
    def name(self) -> str:
        return "test_agent"
    
    def validate_input(self, state: ProjectEstimationState) -> bool:
        if state.estimation_id == "INVALID":
            raise AgentValidationError(
                agent_name=self.name,
                validation_message="Invalid estimation ID"
            )
        return True
    
    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        return ("system prompt", "user prompt")
    
    def _parse_response(self, raw_response: str) -> dict[str, any]:
        return {"parsed": "data"}
    
    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, any]
    ) -> ProjectEstimationState:
        state.estimation_id = "UPDATED"
        return state


@pytest.mark.asyncio
async def test_agent_execution_success(mock_llm_client, empty_estimation_state):
    """Test successful agent execution."""
    agent = ConcreteTestAgent(mock_llm_client)
    
    result = await agent.execute(empty_estimation_state)
    
    assert result.estimation_id == "UPDATED"
    assert len(result.audit_trail.executions) == 1
    
    execution = result.audit_trail.executions[0]
    assert execution.agent_name == "test_agent"
    assert execution.status == "success"
    assert execution.completed_at is not None


@pytest.mark.asyncio
async def test_agent_validation_failure(mock_llm_client):
    """Test agent validation failure."""
    agent = ConcreteTestAgent(mock_llm_client)
    state = ProjectEstimationState(estimation_id="INVALID")
    
    with pytest.raises(AgentValidationError) as exc_info:
        await agent.execute(state)
    
    assert "Invalid estimation ID" in str(exc_info.value)


@pytest.mark.asyncio
async def test_agent_execution_error(mock_llm_client, empty_estimation_state):
    """Test agent execution error handling."""
    agent = ConcreteTestAgent(mock_llm_client)
    
    # Make LLM client raise error
    mock_llm_client.complete.side_effect = Exception("LLM error")
    
    with pytest.raises(AgentExecutionError) as exc_info:
        await agent.execute(empty_estimation_state)
    
    assert "test_agent" in str(exc_info.value)
    
    # Verify failed execution was recorded
    assert len(empty_estimation_state.audit_trail.executions) == 1
    execution = empty_estimation_state.audit_trail.executions[0]
    assert execution.status == "failed"


@pytest.mark.asyncio
async def test_agent_audit_trail_metadata(mock_llm_client, empty_estimation_state):
    """Test that audit trail contains proper metadata."""
    agent = ConcreteTestAgent(mock_llm_client)
    
    result = await agent.execute(empty_estimation_state)
    
    execution = result.audit_trail.executions[0]
    assert execution.agent_name == "test_agent"
    assert execution.input_hash != execution.output_hash  # State was modified
    assert "execution_time_ms" in execution.metadata
    assert isinstance(execution.metadata["execution_time_ms"], (int, float))
