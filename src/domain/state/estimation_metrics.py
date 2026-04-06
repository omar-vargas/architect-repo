"""Estimation metrics domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import ProjectPhase


class EffortBreakdown(BaseModel):
    """Effort breakdown by phase and role."""

    by_phase: dict[ProjectPhase, float] = Field(
        default_factory=dict, description="Effort hours by project phase"
    )
    by_role: dict[str, float] = Field(
        default_factory=dict, description="Effort hours by role type"
    )
    by_epic: dict[str, float] = Field(
        default_factory=dict, description="Effort hours by epic"
    )


class ParametricCoefficients(BaseModel):
    """Parametric coefficients used in estimation."""

    complexity_multiplier: float = Field(
        1.0, ge=0.5, le=3.0, description="Complexity adjustment factor"
    )
    integration_multiplier: float = Field(
        1.0, ge=0.8, le=2.5, description="Integration complexity factor"
    )
    technology_risk_multiplier: float = Field(
        1.0, ge=0.9, le=2.0, description="Technology risk factor"
    )
    team_experience_multiplier: float = Field(
        1.0, ge=0.8, le=1.5, description="Team experience adjustment"
    )
    testing_overhead: float = Field(
        0.25, ge=0.1, le=0.5, description="Testing overhead as % of dev effort"
    )
    requirements_overhead: float = Field(
        0.15, ge=0.05, le=0.3, description="Requirements/design as % of total"
    )
    deployment_overhead: float = Field(
        0.10, ge=0.05, le=0.2, description="Deployment/support as % of total"
    )


class EstimationMetrics(BaseModel):
    """Complete estimation metrics for the project."""

    total_effort_hours: float = Field(0.0, ge=0, description="Total estimated effort in hours")
    effort_breakdown: EffortBreakdown = Field(
        default_factory=EffortBreakdown, description="Detailed effort breakdown"
    )
    parametric_coefficients: ParametricCoefficients = Field(
        default_factory=ParametricCoefficients, description="Coefficients used in estimation"
    )
    complexity_factor: float = Field(
        1.0, ge=0.5, le=3.0, description="Overall complexity factor applied"
    )
    base_effort_hours: float = Field(
        0.0, ge=0, description="Base effort before adjustments"
    )
    contingency_percentage: float = Field(
        0.15, ge=0.0, le=0.5, description="Contingency buffer percentage"
    )
    contingency_hours: float = Field(
        0.0, ge=0, description="Contingency hours calculated"
    )
    total_with_contingency: float = Field(
        0.0, ge=0, description="Total effort including contingency"
    )
    estimation_method: str = Field(
        "parametric", description="Primary estimation method used"
    )
    confidence_interval: tuple[float, float] = Field(
        (0.0, 0.0), description="Lower and upper bounds (min, max) hours"
    )
    assumptions: list[str] = Field(
        default_factory=list, description="Key estimation assumptions"
    )

    def calculate_contingency(self) -> None:
        """Calculate contingency hours and total with contingency."""
        self.contingency_hours = self.total_effort_hours * self.contingency_percentage
        self.total_with_contingency = self.total_effort_hours + self.contingency_hours

    def calculate_confidence_interval(self, variance_percentage: float = 0.20) -> None:
        """Calculate confidence interval based on variance percentage."""
        variance = self.total_with_contingency * variance_percentage
        self.confidence_interval = (
            self.total_with_contingency - variance,
            self.total_with_contingency + variance,
        )

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "total_effort_hours": 8000.0,
                "base_effort_hours": 6500.0,
                "complexity_factor": 1.23,
                "contingency_percentage": 0.15,
                "contingency_hours": 1200.0,
                "total_with_contingency": 9200.0,
                "confidence_interval": [7360.0, 11040.0],
            }
        }
