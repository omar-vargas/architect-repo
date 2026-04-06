"""Tests for PoC estimation endpoint."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from src.api.main import app
from src.api.models import EstimateRequest
from src.domain.enums import ComplexityLevel, ProjectType
from src.domain.state.solution_profile import (
    ArchitecturePattern,
    SolutionProfile,
    TechnologyStack,
)


# Test client
client = TestClient(app)


@pytest.fixture
def sample_request():
    """Sample estimation request."""
    return {
        "estimation_id": "TEST-001",
        "project_name": "Test Healthcare Portal",
        "client_name": "Test Health Authority",
        "sector": "healthcare",
        "business_drivers": [
            "Improve patient engagement",
            "Reduce costs"
        ],
        "technical_drivers": [
            "Cloud-native",
            "Mobile-first"
        ],
        "constraints": [
            "12 months",
            "$2M budget"
        ],
        "requirements_summary": "Modernize patient portal",
        "existing_systems": ["Legacy EMR"],
        "expected_scale": "50k users"
    }


@pytest.fixture
def mock_solution_profile():
    """Mock solution profile."""
    return SolutionProfile(
        project_type=ProjectType.WEB_APPLICATION,
        complexity_level=ComplexityLevel.MEDIUM,
        architecture_patterns=[
            ArchitecturePattern(
                pattern_name="Microservices",
                description="Service-oriented architecture",
                rationale="Scalability"
            )
        ],
        technology_stack=TechnologyStack(
            frontend=["React"],
            backend=["Node.js"],
            database=["PostgreSQL"],
            infrastructure=["Azure"],
            integration=["REST"],
            devops=["Azure DevOps"]
        ),
        solution_summary="Modern web application",
        key_differentiators=["Real-time updates"],
        technical_challenges=["Legacy integration"],
        compliance_requirements=["HIPAA"],
        scalability_considerations="Horizontal scaling"
    )


class TestPoCEstimationEndpoint:
    """Tests for /poc/estimate endpoint."""

    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/poc/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "poc-estimation"

    def test_root_endpoint(self):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["estimate"] == "/poc/estimate"

    @patch('src.api.routes.poc_estimation._create_estimation_flow')
    def test_estimate_success(
        self,
        mock_create_flow,
        sample_request,
        mock_solution_profile
    ):
        """Test successful estimation."""
        # Mock flow
        mock_flow = MagicMock()
        mock_response = MagicMock()
        mock_response.estimation_id = "TEST-001"
        mock_response.solution_profile = {
            "project_type": "web_application",
            "complexity_level": "medium",
            "architecture_patterns": [
                {
                    "pattern_name": "Microservices",
                    "description": "Service-oriented architecture",
                    "rationale": "Scalability"
                }
            ],
            "technology_stack": {
                "frontend": ["React"],
                "backend": ["Node.js"],
                "database": ["PostgreSQL"],
                "infrastructure": ["Azure"],
                "integration": ["REST"],
                "devops": ["Azure DevOps"]
            },
            "solution_summary": "Modern web application",
            "key_differentiators": ["Real-time updates"],
            "technical_challenges": ["Legacy integration"],
            "compliance_requirements": ["HIPAA"],
            "scalability_considerations": "Horizontal scaling"
        }
        mock_response.confidence_scores = {"solution_profile": 0.85}
        mock_response.curated_context = None
        mock_response.workbook_json = None
        mock_response.recommendation_bundle = None
        mock_response.warnings = []
        mock_response.retrieval_confidence = None
        mock_response.search_query_used = None
        mock_response.processes_analyzed = []
        
        mock_flow.execute = AsyncMock(return_value=mock_response)
        mock_create_flow.return_value = mock_flow
        
        # Execute request
        response = client.post("/poc/estimate", json=sample_request)
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["estimation_id"] == "TEST-001"
        assert "solution_profile" in data
        assert data["solution_profile"]["project_type"] == "web_application"
        assert data["solution_profile"]["complexity_level"] == "medium"
        assert "confidence_scores" in data

    def test_estimate_missing_required_field(self):
        """Test estimation with missing required field."""
        invalid_request = {
            "project_name": "Test Project",
            # Missing estimation_id
        }
        
        response = client.post("/poc/estimate", json=invalid_request)
        
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    @patch('src.api.routes.poc_estimation._create_estimation_flow')
    def test_estimate_agent_failure(self, mock_create_flow, sample_request):
        """Test estimation when agent fails."""
        # Mock flow to raise error
        mock_flow = MagicMock()
        mock_flow.execute = AsyncMock(
            side_effect=ValueError("Agent execution failed")
        )
        mock_create_flow.return_value = mock_flow
        
        response = client.post("/poc/estimate", json=sample_request)
        
        assert response.status_code == 422
        data = response.json()
        assert "Agent execution failed" in data["detail"]

    @patch('src.api.routes.poc_estimation._create_estimation_flow')
    def test_estimate_internal_error(self, mock_create_flow, sample_request):
        """Test estimation with internal error."""
        # Mock flow to raise unexpected error
        mock_flow = MagicMock()
        mock_flow.execute = AsyncMock(
            side_effect=Exception("Unexpected error")
        )
        mock_create_flow.return_value = mock_flow
        
        response = client.post("/poc/estimate", json=sample_request)
        
        assert response.status_code == 500
        data = response.json()
        assert "Agent execution failed" in data["detail"]

    def test_estimate_request_validation(self, sample_request):
        """Test request model validation."""
        # Test valid request
        request = EstimateRequest(**sample_request)
        assert request.estimation_id == "TEST-001"
        assert len(request.business_drivers) == 2
        
        # Test request with defaults
        minimal_request = {
            "estimation_id": "TEST-002",
            "project_name": "Minimal Project",
            "client_name": "Minimal Client",
            "sector": "general"
        }
        request = EstimateRequest(**minimal_request)
        assert request.business_drivers == []
        assert request.requirements_summary == ""


class TestEstimationFlow:
    """Tests for estimation flow orchestration."""

    @patch('src.services.estimation_flow.ProcessContextAgent')
    @patch('src.services.estimation_flow.SolutionClassificationAgent')
    async def test_flow_execution(
        self,
        mock_solution_agent_class,
        mock_process_agent_class,
        sample_request,
        mock_solution_profile
    ):
        """Test full flow execution."""
        from src.services.estimation_flow import EstimationFlow, create_initial_state
        from src.domain.state.project_context import ProjectContext
        
        # Mock agents
        mock_process_agent = MagicMock()
        mock_solution_agent = MagicMock()
        
        # Mock process agent execution
        async def mock_process_execute(state):
            state.project_context = ProjectContext(
                project_name="Test Project",
                client_name="Test Client",
                sector="healthcare",
                business_drivers=["Driver 1"],
                technical_drivers=["Tech 1"],
                constraints=[],
                requirements_summary="Test summary",
                existing_systems=[],
                expected_scale="100k users"
            )
            return state
        
        mock_process_agent.execute = mock_process_execute
        
        # Mock solution agent execution
        async def mock_solution_execute(state):
            state.solution_profile = mock_solution_profile
            state.confidence_scores.solution_profile = 0.85
            return state
        
        mock_solution_agent.execute = mock_solution_execute
        
        # Create flow
        flow = EstimationFlow(
            requirements_structuring_agent=None,
            process_context_agent=mock_process_agent,
            solution_classification_agent=mock_solution_agent
        )
        
        # Execute
        request = EstimateRequest(**sample_request)
        response = await flow.execute(request)
        
        # Assertions
        assert response.estimation_id == "TEST-001"
        assert response.solution_profile.project_type == "web_application"
        assert response.confidence_scores.solution_profile == 0.85


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
