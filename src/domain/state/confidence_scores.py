"""Confidence scores domain models."""

from pydantic import BaseModel, Field, field_validator


class ConfidenceScores(BaseModel):
    """Confidence scores for each section of the estimation state."""

    project_context: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in project context data")
    solution_profile: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in solution classification")
    functional_scope: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in functional scope")
    estimation_metrics: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in estimation metrics")
    cloud_architecture: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in cloud architecture")
    staffing_plan: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in staffing plan")
    risk_profile: float = Field(0.0, ge=0.0, le=1.0, description="Confidence in risk analysis")
    overall: float = Field(0.0, ge=0.0, le=1.0, description="Overall confidence score")

    @field_validator("overall", mode="before")
    @classmethod
    def calculate_overall(cls, v: float, info: any) -> float:
        """Calculate overall confidence as weighted average if not provided."""
        if v == 0.0 and info.data:
            # Calculate weighted average of all confidence scores
            scores = [
                info.data.get("project_context", 0.0),
                info.data.get("solution_profile", 0.0),
                info.data.get("functional_scope", 0.0),
                info.data.get("estimation_metrics", 0.0),
                info.data.get("cloud_architecture", 0.0),
                info.data.get("staffing_plan", 0.0),
                info.data.get("risk_profile", 0.0),
            ]
            non_zero_scores = [s for s in scores if s > 0.0]
            if non_zero_scores:
                return sum(non_zero_scores) / len(non_zero_scores)
        return v

    def update_overall(self) -> None:
        """Recalculate overall confidence score."""
        scores = [
            self.project_context,
            self.solution_profile,
            self.functional_scope,
            self.estimation_metrics,
            self.cloud_architecture,
            self.staffing_plan,
            self.risk_profile,
        ]
        non_zero_scores = [s for s in scores if s > 0.0]
        if non_zero_scores:
            self.overall = sum(non_zero_scores) / len(non_zero_scores)
