"""Integration tests for LangGraph workflow."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.agents.registry import AgentRegistry
from src.config.container import DIContainer
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.orchestration.graph_builder import EstimationGraphBuilder
from src.orchestration.graph_state import GraphState


@pytest.fixture
def mock_container():
    """Mock DI container for testing."""
    container = MagicMock(spec=DIContainer)
    
    # Mock LLM client
    mock_llm = AsyncMock()
    mock_llm.complete = AsyncMock(return_value='{"test": "response"}')
    container.get_llm_client.return_value = mock_llm
    
    # Mock search client e índices por agente
    mock_search_client = MagicMock()
    mock_search_client.semantic_search = AsyncMock(return_value=[])
    container.get_search_client.return_value = mock_search_client
    container.get_agent_index_names.return_value = ["epm-documents"]

    # build_agent_registry() returns registry populated by registries in real app; for tests use a pre-built registry
    agent_names = [
        "requirements_structuring",
        "process_context",
        "solution_classification",
        "pattern_recommendation",
        "functional_scope",
        "parametric_estimation",
        "cloud_architecture",
        "staffing",
        "risk_analysis",
        "excel_aggregator",
    ]
    mock_registry = AgentRegistry()
    for name in agent_names:
        mock_agent = MagicMock()
        mock_agent.name = name
        mock_registry.register(mock_agent)
    container.build_agent_registry.return_value = mock_registry
    
    return container


@pytest.mark.asyncio
async def test_graph_initialization_node():
    """Test that initialization node creates proper state."""
    from src.orchestration.nodes import initialization_node
    
    initial_state: GraphState = {
        "estimation_id": "TEST-INIT-001",
        "project_query": "Test query",
    }
    
    result = initialization_node(initial_state)
    
    assert "estimation_state" in result
    assert isinstance(result["estimation_state"], ProjectEstimationState)
    assert result["current_phase"] == "initialization"
    assert result["retry_count"] == 0


@pytest.mark.asyncio
async def test_validation_gate():
    """Test validation gate node."""
    from src.orchestration.validators import validate_project_context
    from src.domain.state.project_context import ProjectContext
    
    # Create state with valid project context
    state: GraphState = {
        "estimation_state": ProjectEstimationState(
            estimation_id="TEST-VAL-001",
            project_context=ProjectContext(
                project_name="Test Project",
                client_name="Test Client",
                sector="test",
            )
        )
    }
    
    result = validate_project_context(state)
    
    assert result["validation_passed"] is True
    assert result.get("error_message") is None


@pytest.mark.asyncio
async def test_validation_gate_failure():
    """Test validation gate failure."""
    from src.orchestration.validators import validate_project_context
    
    # Create state WITHOUT project context
    state: GraphState = {
        "estimation_state": ProjectEstimationState(estimation_id="TEST-VAL-002")
    }
    
    result = validate_project_context(state)
    
    assert result["validation_passed"] is False
    assert result["error_message"] is not None


@pytest.mark.asyncio
async def test_conditional_routing():
    """Test conditional edge routing."""
    from src.orchestration.edges import route_validation
    
    # Test pass case
    state_pass: GraphState = {"validation_passed": True}
    assert route_validation(state_pass) == "pass"
    
    # Test fail case
    state_fail: GraphState = {"validation_passed": False}
    assert route_validation(state_fail) == "fail"


@pytest.mark.asyncio
async def test_agent_registry_in_graph(mock_container):
    """Test that agents are properly registered in graph builder."""
    builder = EstimationGraphBuilder(mock_container)
    registry = builder.get_agent_registry()
    
    assert isinstance(registry, AgentRegistry)
    # Nodos de agente del grafo canónico (mock)
    assert registry.count() == 10

    assert registry.has("requirements_structuring")
    assert registry.has("process_context")
    assert registry.has("solution_classification")
    assert registry.has("pattern_recommendation")
    assert registry.has("functional_scope")
    assert registry.has("parametric_estimation")
    assert registry.has("cloud_architecture")
    assert registry.has("staffing")
    assert registry.has("risk_analysis")
    assert registry.has("excel_aggregator")


def test_route_context_validation_pass_and_retry():
    from src.orchestration.edges import route_context_validation

    s_ok: GraphState = {"validation_passed": True, "retry_count": 0}
    assert route_context_validation(s_ok) == "pass"

    s_retry: GraphState = {"validation_passed": False, "retry_count": 0}
    assert route_context_validation(s_retry) == "retry"
    assert s_retry["retry_count"] == 1

    s_force: GraphState = {"validation_passed": False, "retry_count": 2}
    assert route_context_validation(s_force) == "pass"
    assert s_force["validation_passed"] is True
    assert s_force["retry_count"] == 0


def test_route_final_validation_always_pass():
    from src.orchestration.edges import route_final_validation

    s1: GraphState = {"validation_passed": True}
    assert route_final_validation(s1) == "pass"

    s2: GraphState = {"validation_passed": False, "error_message": "missing"}
    assert route_final_validation(s2) == "pass"
    assert s2["validation_passed"] is True
