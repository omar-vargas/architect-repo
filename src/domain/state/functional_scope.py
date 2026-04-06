"""Functional scope domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import ComplexityLevel, IntegrationType


class Feature(BaseModel):
    """Individual feature within an epic."""

    name: str = Field(..., description="Feature name")
    description: str = Field(..., description="Feature description")
    acceptance_criteria: list[str] = Field(
        default_factory=list, description="Acceptance criteria"
    )
    complexity: ComplexityLevel = Field(..., description="Feature complexity")
    estimated_story_points: int = Field(..., ge=1, le=100, description="Story points estimate")
    dependencies: list[str] = Field(
        default_factory=list, description="Dependencies on other features"
    )


class Epic(BaseModel):
    """Epic grouping multiple features."""

    name: str = Field(..., description="Epic name")
    description: str = Field(..., description="Epic description")
    features: list[Feature] = Field(default_factory=list, description="Features in this epic")
    complexity: ComplexityLevel = Field(..., description="Epic complexity level")
    business_value: str = Field("", description="Business value statement")
    priority: int = Field(1, ge=1, le=10, description="Priority (1=highest, 10=lowest)")

    def total_story_points(self) -> int:
        """Calculate total story points for all features in epic."""
        return sum(f.estimated_story_points for f in self.features)


class Integration(BaseModel):
    """System integration requirement."""

    system_name: str = Field(..., description="Name of the system to integrate with")
    integration_type: IntegrationType = Field(..., description="Type of integration")
    description: str = Field(..., description="Integration description")
    complexity: ComplexityLevel = Field(..., description="Integration complexity")
    data_volume: str = Field("", description="Expected data volume")
    frequency: str = Field("", description="Integration frequency (real-time, batch, etc.)")
    dependencies: list[str] = Field(
        default_factory=list, description="Dependencies on other integrations"
    )


class TechnicalComponent(BaseModel):
    """Technical component or infrastructure element."""

    name: str = Field(..., description="Component name")
    category: str = Field(..., description="Component category (auth, messaging, cache, etc.)")
    description: str = Field(..., description="Component description")
    complexity: ComplexityLevel = Field(..., description="Implementation complexity")
    justification: str = Field("", description="Justification for including this component")
    alternatives_considered: list[str] = Field(
        default_factory=list, description="Alternative solutions considered"
    )


class FunctionalScope(BaseModel):
    """Complete functional scope of the project."""

    epics: list[Epic] = Field(default_factory=list, description="Project epics")
    integrations: list[Integration] = Field(
        default_factory=list, description="Required integrations"
    )
    technical_components: list[TechnicalComponent] = Field(
        default_factory=list, description="Technical components"
    )
    total_feature_count: int = Field(0, ge=0, description="Total number of features")
    total_story_points: int = Field(0, ge=0, description="Total story points across all epics")
    scope_summary: str = Field("", description="High-level scope summary")
    out_of_scope: list[str] = Field(
        default_factory=list, description="Explicitly out-of-scope items"
    )
    assumptions: list[str] = Field(default_factory=list, description="Scope assumptions")

    def calculate_totals(self) -> None:
        """Calculate total feature count and story points."""
        self.total_feature_count = sum(len(epic.features) for epic in self.epics)
        self.total_story_points = sum(epic.total_story_points() for epic in self.epics)

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "total_feature_count": 45,
                "total_story_points": 320,
                "scope_summary": "Patient portal with 5 major modules and 3 system integrations",
            }
        }
