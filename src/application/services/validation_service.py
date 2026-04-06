"""State validation service."""

import logging
from typing import Optional

from src.core.exceptions import StateValidationError
from src.domain.state.project_estimation_state import ProjectEstimationState


class ValidationService:
    """
    Service for validating estimation state.
    
    Provides validation methods for:
    - Individual sections
    - Complete state
    - Confidence thresholds
    - Data quality checks
    """

    def __init__(self, logger: Optional[logging.Logger] = None):
        """
        Initialize validation service.
        
        Args:
            logger: Optional logger
        """
        self._logger = logger or logging.getLogger(self.__class__.__name__)

    def validate_complete(self, state: ProjectEstimationState) -> bool:
        """
        Validate that all sections are complete.
        
        Args:
            state: Estimation state to validate
            
        Returns:
            True if all sections present
            
        Raises:
            StateValidationError: If validation fails
        """
        missing = state.get_missing_sections()
        
        if missing:
            raise StateValidationError(
                section="all",
                message=f"Missing required sections: {', '.join(missing)}"
            )
        
        return True

    def validate_confidence(
        self, state: ProjectEstimationState, min_threshold: float = 0.6
    ) -> bool:
        """
        Validate that confidence scores meet minimum threshold.
        
        Args:
            state: Estimation state to validate
            min_threshold: Minimum confidence required
            
        Returns:
            True if confidence meets threshold
            
        Raises:
            StateValidationError: If confidence too low
        """
        confidence = state.confidence_scores.overall
        
        if confidence < min_threshold:
            raise StateValidationError(
                section="confidence",
                message=f"Confidence {confidence:.2f} below threshold {min_threshold:.2f}"
            )
        
        return True

    def validate_section(
        self, state: ProjectEstimationState, section_name: str
    ) -> bool:
        """
        Validate a specific state section.
        
        Args:
            state: Estimation state
            section_name: Name of section to validate
            
        Returns:
            True if section is valid
            
        Raises:
            StateValidationError: If validation fails
        """
        section = getattr(state, section_name, None)
        
        if section is None:
            raise StateValidationError(
                section=section_name,
                message=f"Section '{section_name}' is missing"
            )
        
        # Section-specific validation
        if section_name == "project_context":
            if not section.project_name:
                raise StateValidationError(
                    section=section_name,
                    message="Project name is required"
                )
            if not section.client_name:
                raise StateValidationError(
                    section=section_name,
                    message="Client name is required"
                )
        
        elif section_name == "functional_scope":
            if section.total_feature_count == 0:
                raise StateValidationError(
                    section=section_name,
                    message="At least one feature is required"
                )
        
        elif section_name == "estimation_metrics":
            if section.total_effort_hours <= 0:
                raise StateValidationError(
                    section=section_name,
                    message="Total effort hours must be positive"
                )
        
        return True

    def get_validation_report(self, state: ProjectEstimationState) -> dict[str, any]:
        """
        Generate comprehensive validation report.
        
        Args:
            state: Estimation state
            
        Returns:
            Dictionary with validation results
        """
        report = {
            "is_complete": state.is_complete(),
            "completion_percentage": state.get_completion_percentage(),
            "missing_sections": state.get_missing_sections(),
            "overall_confidence": state.confidence_scores.overall,
            "section_confidences": {
                "project_context": state.confidence_scores.project_context,
                "solution_profile": state.confidence_scores.solution_profile,
                "functional_scope": state.confidence_scores.functional_scope,
                "estimation_metrics": state.confidence_scores.estimation_metrics,
                "cloud_architecture": state.confidence_scores.cloud_architecture,
                "staffing_plan": state.confidence_scores.staffing_plan,
                "risk_profile": state.confidence_scores.risk_profile,
            },
            "validation_warnings": [],
        }

        # Check for warnings
        if state.confidence_scores.overall < 0.7:
            report["validation_warnings"].append("Low overall confidence score")
        
        if state.estimation_metrics and state.estimation_metrics.total_effort_hours < 100:
            report["validation_warnings"].append("Unusually low effort estimate")
        
        if state.risk_profile and len(state.risk_profile.risks) < 3:
            report["validation_warnings"].append("Limited risk analysis")
        
        return report
