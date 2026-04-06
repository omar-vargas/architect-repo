"""Solution profile domain models."""

from pydantic import BaseModel, Field

from src.domain.enums import ComplexityLevel, ProjectType


class ArchitecturePattern(BaseModel):
    """Architecture pattern recommendation."""

    pattern_name: str = Field(..., description="Name of the architecture pattern")
    description: str = Field(..., description="Description of how pattern applies")
    rationale: str = Field(..., description="Why this pattern is recommended")


class TechnologyStack(BaseModel):
    """Recommended technology stack."""

    frontend: list[str] = Field(default_factory=list, description="Frontend technologies")
    backend: list[str] = Field(default_factory=list, description="Backend technologies")
    database: list[str] = Field(default_factory=list, description="Database technologies")
    infrastructure: list[str] = Field(default_factory=list, description="Infrastructure/platform")
    integration: list[str] = Field(default_factory=list, description="Integration technologies")
    devops: list[str] = Field(default_factory=list, description="DevOps tools")


class SolutionProfile(BaseModel):
    """Solution classification and profile."""

    project_type: ProjectType = Field(..., description="Classified project type")
    complexity_level: ComplexityLevel = Field(..., description="Overall solution complexity")
    pattern_id: str | None = Field(
        default=None,
        description="Recommended canonical pattern id (if available)",
    )
    architecture_patterns: list[ArchitecturePattern] = Field(
        default_factory=list, description="Recommended architecture patterns"
    )
    technology_stack: TechnologyStack = Field(
        default_factory=TechnologyStack, description="Recommended technology stack"
    )
    solution_summary: str = Field(
        "", description="High-level summary of the solution approach"
    )
    key_differentiators: list[str] = Field(
        default_factory=list, description="Key differentiating features or capabilities"
    )
    technical_challenges: list[str] = Field(
        default_factory=list, description="Anticipated technical challenges"
    )
    compliance_requirements: list[str] = Field(
        default_factory=list, description="Compliance and regulatory requirements"
    )
    scalability_considerations: str = Field(
        "", description="Scalability and performance considerations"
    )
    gaps: list[dict[str, str]] = Field(
        default_factory=list,
        description="Missing key information to avoid unsupported inferences",
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "project_type": "web_application",
                "complexity_level": "high",
                "architecture_patterns": [
                    {
                        "pattern_name": "Microservices",
                        "description": "Service-oriented architecture with independent deployments",
                        "rationale": "Supports scalability and team independence",
                    }
                ],
                "solution_summary": "Cloud-native web application with microservices architecture",
                "key_differentiators": ["Real-time collaboration", "AI-powered recommendations"],
                "technical_challenges": [
                    "Data consistency across services",
                    "Real-time synchronization",
                ],
            }
        }
