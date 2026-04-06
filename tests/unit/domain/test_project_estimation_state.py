"""Tests for ProjectEstimationState domain model."""

import pytest

from src.domain.state.project_estimation_state import ProjectEstimationState


def test_empty_state_not_complete():
    """Test that empty state is not complete."""
    state = ProjectEstimationState(estimation_id="TEST-001")
    
    assert not state.is_complete()
    assert state.get_completion_percentage() == 0.0
    assert len(state.get_missing_sections()) == 7


def test_state_completion_percentage(sample_estimation_state):
    """Test completion percentage calculation."""
    # Has 2 out of 7 sections
    completion = sample_estimation_state.get_completion_percentage()
    
    assert completion > 0
    assert completion < 100
    assert abs(completion - 28.57) < 0.1  # 2/7 ≈ 28.57%


def test_get_missing_sections(sample_estimation_state):
    """Test identification of missing sections."""
    missing = sample_estimation_state.get_missing_sections()
    
    assert "project_context" not in missing  # Present
    assert "solution_profile" not in missing  # Present
    assert "functional_scope" in missing
    assert "estimation_metrics" in missing
    assert "cloud_architecture" in missing
    assert "staffing_plan" in missing
    assert "risk_profile" in missing


def test_to_excel_variables(sample_estimation_state):
    """Test conversion to Excel variables."""
    variables = sample_estimation_state.to_excel_variables()
    
    assert variables["estimation_id"] == "TEST-EST-001"
    assert variables["project_name"] == "Healthcare Portal Modernization"
    assert variables["client_name"] == "Regional Health Authority"
    assert variables["project_type"] == "web_application"
    assert variables["complexity_level"] == "high"
    assert "overall_confidence" in variables


def test_update_timestamp(empty_estimation_state):
    """Test timestamp update."""
    original_timestamp = empty_estimation_state.last_updated
    
    empty_estimation_state.update_timestamp()
    
    assert empty_estimation_state.last_updated >= original_timestamp


def test_state_serialization(sample_estimation_state):
    """Test Pydantic serialization."""
    # Should serialize to dict
    data = sample_estimation_state.model_dump()
    assert isinstance(data, dict)
    assert data["estimation_id"] == "TEST-EST-001"
    
    # Should serialize to JSON
    json_str = sample_estimation_state.model_dump_json()
    assert isinstance(json_str, str)
    assert "TEST-EST-001" in json_str
    
    # Should deserialize from JSON
    restored = ProjectEstimationState.model_validate_json(json_str)
    assert restored.estimation_id == sample_estimation_state.estimation_id
