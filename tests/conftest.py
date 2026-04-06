"""Shared test fixtures and configuration."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.core.interfaces.search_interface import SearchResult
from src.domain.enums import ComplexityLevel, ProjectType
from src.domain.state.project_context import ProjectContext
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.domain.state.solution_profile import SolutionProfile, TechnologyStack


@pytest.fixture
def mock_llm_client():
    """Mock LLM client for testing."""
    client = AsyncMock()
    client.complete = AsyncMock(return_value='{"test": "response"}')
    client.complete_json = AsyncMock(return_value={"test": "response"})
    return client


@pytest.fixture
def mock_search_service():
    """Mock search service for testing."""
    service = AsyncMock()
    service.semantic_search = AsyncMock(return_value=[
        SearchResult(
            document_id="test-1",
            title="Test Document",
            content="Test content for project estimation",
            score=0.95,
        )
    ])
    service.hybrid_search = AsyncMock(return_value=[])
    service.keyword_search = AsyncMock(return_value=[])
    return service


@pytest.fixture
def sample_project_context() -> ProjectContext:
    """Sample project context for testing."""
    return ProjectContext(
        project_name="Healthcare Portal Modernization",
        client_name="Regional Health Authority",
        sector="healthcare",
        business_drivers=[
            "Improve patient engagement",
            "Reduce administrative overhead",
            "Comply with HIPAA regulations",
        ],
        technical_drivers=[
            "Cloud-native architecture",
            "Mobile-first design",
            "Real-time data sync",
        ],
        constraints=["12-month timeline", "$2M budget cap", "HIPAA compliance mandatory"],
        requirements_summary="Modernize legacy patient portal with mobile support",
        existing_systems=["Legacy EMR", "Billing system", "Lab integration"],
        target_users="50,000 patients, 500 healthcare staff",
        expected_scale="100k monthly active users, 1M records",
        retrieval_confidence=0.85,
    )


@pytest.fixture
def sample_solution_profile() -> SolutionProfile:
    """Sample solution profile for testing."""
    return SolutionProfile(
        project_type=ProjectType.WEB_APPLICATION,
        complexity_level=ComplexityLevel.HIGH,
        technology_stack=TechnologyStack(
            frontend=["React", "TypeScript"],
            backend=["Python", "FastAPI"],
            database=["PostgreSQL", "Redis"],
            infrastructure=["Azure App Service", "Azure SQL"],
            integration=["REST API", "Azure Service Bus"],
            devops=["GitHub Actions", "Docker"],
        ),
        solution_summary="Cloud-native web application with microservices architecture",
        key_differentiators=["Real-time collaboration", "AI-powered recommendations"],
        technical_challenges=["Data consistency across services", "Real-time synchronization"],
    )


@pytest.fixture
def sample_estimation_state(
    sample_project_context, sample_solution_profile
) -> ProjectEstimationState:
    """Sample estimation state with some sections populated."""
    state = ProjectEstimationState(
        estimation_id="TEST-EST-001",
        project_context=sample_project_context,
        solution_profile=sample_solution_profile,
    )
    state.confidence_scores.project_context = 0.85
    state.confidence_scores.solution_profile = 0.80
    return state


@pytest.fixture
def empty_estimation_state() -> ProjectEstimationState:
    """Empty estimation state for testing initialization."""
    return ProjectEstimationState(estimation_id="TEST-EMPTY-001")
