"""Risk profile domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import RiskLevel


class Risk(BaseModel):
    """Individual risk item."""

    risk_id: str = Field(..., description="Unique risk identifier")
    category: str = Field(..., description="Risk category (technical, schedule, resource, etc.)")
    title: str = Field(..., description="Risk title")
    description: str = Field(..., description="Detailed risk description")
    probability: RiskLevel = Field(..., description="Likelihood of occurrence")
    impact: RiskLevel = Field(..., description="Impact if it occurs")
    risk_score: float = Field(
        0.0, ge=0, le=100, description="Calculated risk score (probability x impact)"
    )
    mitigation_strategy: str = Field("", description="How to mitigate this risk")
    contingency_plan: str = Field("", description="Contingency plan if risk materializes")
    owner: str = Field("", description="Risk owner/responsible party")
    status: str = Field("open", description="Risk status (open, mitigated, closed)")

    def calculate_risk_score(self) -> None:
        """Calculate numerical risk score from probability and impact."""
        prob_map = {RiskLevel.LOW: 1, RiskLevel.MEDIUM: 2, RiskLevel.HIGH: 3, RiskLevel.CRITICAL: 4}
        impact_map = {RiskLevel.LOW: 5, RiskLevel.MEDIUM: 10, RiskLevel.HIGH: 20, RiskLevel.CRITICAL: 25}
        
        prob_value = prob_map.get(self.probability, 1)
        impact_value = impact_map.get(self.impact, 5)
        
        self.risk_score = prob_value * impact_value


class RiskCategory(BaseModel):
    """Risks grouped by category."""

    category_name: str = Field(..., description="Risk category name")
    risks: list[Risk] = Field(default_factory=list, description="Risks in this category")
    category_summary: str = Field("", description="Summary of risks in this category")

    def get_critical_risks(self) -> list[Risk]:
        """Get all critical and high-impact risks in this category."""
        return [
            r for r in self.risks
            if r.impact in [RiskLevel.HIGH, RiskLevel.CRITICAL]
            or r.probability in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        ]


class RiskProfile(BaseModel):
    """Complete risk profile for the project."""

    risks: list[Risk] = Field(default_factory=list, description="All identified risks")
    risk_categories: list[RiskCategory] = Field(
        default_factory=list, description="Risks grouped by category"
    )
    overall_risk_level: RiskLevel = Field(
        RiskLevel.MEDIUM, description="Overall project risk level"
    )
    top_risks: list[str] = Field(
        default_factory=list, description="Top 5-10 risk IDs by score"
    )
    risk_summary: str = Field("", description="Executive summary of risk profile")
    total_contingency_hours: float = Field(
        0.0, ge=0, description="Total contingency buffer for risks"
    )
    contingency_cost: float = Field(
        0.0, ge=0, description="Cost impact of contingency"
    )
    risk_mitigation_actions: list[str] = Field(
        default_factory=list, description="Concrete risk mitigation actions"
    )
    assumptions: list[str] = Field(
        default_factory=list, description="Key risk assessment assumptions"
    )

    def calculate_top_risks(self, count: int = 10) -> None:
        """Identify top risks by score."""
        sorted_risks = sorted(self.risks, key=lambda r: r.risk_score, reverse=True)
        self.top_risks = [r.risk_id for r in sorted_risks[:count]]

    def calculate_overall_risk_level(self) -> None:
        """Calculate overall project risk level based on risk distribution."""
        if not self.risks:
            self.overall_risk_level = RiskLevel.LOW
            return

        critical_count = sum(1 for r in self.risks if r.risk_score >= 75)
        high_count = sum(1 for r in self.risks if 50 <= r.risk_score < 75)
        
        if critical_count >= 3 or (critical_count >= 1 and high_count >= 5):
            self.overall_risk_level = RiskLevel.CRITICAL
        elif high_count >= 5 or critical_count >= 1:
            self.overall_risk_level = RiskLevel.HIGH
        elif high_count >= 2:
            self.overall_risk_level = RiskLevel.MEDIUM
        else:
            self.overall_risk_level = RiskLevel.LOW

    def get_risks_by_category(self) -> dict[str, list[Risk]]:
        """Group risks by category."""
        grouped: dict[str, list[Risk]] = {}
        for risk in self.risks:
            if risk.category not in grouped:
                grouped[risk.category] = []
            grouped[risk.category].append(risk)
        return grouped

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "overall_risk_level": "high",
                "total_contingency_hours": 1200.0,
                "contingency_cost": 150000.0,
                "risk_summary": "Project has elevated technical complexity and integration risks",
            }
        }
