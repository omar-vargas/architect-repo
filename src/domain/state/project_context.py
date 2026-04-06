"""Project context domain models."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class Evidence(BaseModel):
    """Evidence for a fact from search results."""
    process_id: str = Field(..., description="Process ID from which the fact was extracted")
    chunk_id: str = Field(..., description="Chunk ID containing the evidence")
    doc_name: str = Field(..., description="Document name")
    doc_type: str = Field(..., description="Document type")


class Fact(BaseModel):
    """A fact extracted from search results with evidence."""
    statement: str = Field(..., description="The factual statement")
    evidence: Evidence = Field(..., description="Evidence supporting this fact")
    category: str = Field(..., description="Category: business, technical, constraint, etc.")


class Hypothesis(BaseModel):
    """A reasonable inference based on available evidence."""
    statement: str = Field(..., description="The hypothesis or inference")
    reasoning: str = Field(..., description="Why this inference is reasonable")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in this hypothesis")


class OpenQuestion(BaseModel):
    """Information gap that could impact scope or estimation."""
    question: str = Field(..., description="The question that needs answering")
    impact: str = Field(..., description="How this affects scope or estimation")
    priority: str = Field(..., description="Priority: high, medium, low")


class ProjectContext(BaseModel):
    """Project context information retrieved from Azure Search with structured evidence."""

    # High-level identification
    project_name: str = Field(..., description="Name of the project")
    client_name: str = Field(..., description="Client organization name")
    sector: str = Field(default="general", description="Industry sector (e.g., public, healthcare, finance)")
    
    # Structured facts with evidence
    facts: list[Fact] = Field(
        default_factory=list, description="Facts extracted with explicit evidence"
    )
    
    # Inferences and hypotheses
    hypotheses: list[Hypothesis] = Field(
        default_factory=list, description="Reasonable inferences marked explicitly"
    )
    
    # Information gaps
    open_questions: list[OpenQuestion] = Field(
        default_factory=list, description="Missing information that impacts scope/estimation"
    )
    
    # Legacy fields for backward compatibility
    business_drivers: list[str] = Field(
        default_factory=list, description="Key business drivers and objectives"
    )
    technical_drivers: list[str] = Field(
        default_factory=list, description="Technical requirements and drivers"
    )
    constraints: list[str] = Field(
        default_factory=list, description="Project constraints (budget, timeline, regulatory)"
    )
    requirements_summary: str = Field(
        "", description="High-level summary of requirements from search results"
    )
    existing_systems: list[str] = Field(
        default_factory=list, description="Existing systems to integrate with or replace"
    )
    target_users: str = Field("", description="Target user base description")
    expected_scale: str = Field("", description="Expected system scale (users, data volume, etc.)")
    business_context: dict[str, str] = Field(
        default_factory=dict,
        description="Contexto de negocio capturado en frontend (tabla de negocio)",
    )
    
    # Debug and metadata
    raw_search_results: list[dict[str, Any]] = Field(
        default_factory=list, description="Raw results from Azure Search for reference"
    )
    search_query_used: str = Field("", description="The query used to retrieve this context")
    retrieval_confidence: float = Field(
        0.0, ge=0.0, le=1.0, description="Confidence in search result relevance"
    )
    processes_analyzed: list[str] = Field(
        default_factory=list, description="Process IDs analyzed"
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {
                "project_name": "Healthcare Portal Modernization",
                "client_name": "Regional Health Authority",
                "sector": "healthcare",
                "business_drivers": [
                    "Improve patient engagement",
                    "Reduce administrative overhead",
                    "Comply with HIPAA regulations",
                ],
                "technical_drivers": [
                    "Cloud-native architecture",
                    "Mobile-first design",
                    "Real-time data sync",
                ],
                "constraints": ["12-month timeline", "$2M budget cap", "HIPAA compliance mandatory"],
                "requirements_summary": "Modernize legacy patient portal with mobile support",
                "existing_systems": ["Legacy EMR", "Billing system", "Lab integration"],
                "target_users": "50,000 patients, 500 healthcare staff",
                "expected_scale": "100k monthly active users, 1M records",
                "business_context": {
                    "client_name": "Regional Health Authority",
                    "business_area": "Direccion de TI",
                    "strategic_manager": "Patrocinador Digital",
                    "impacted_area": "Atencion al paciente",
                    "project_objective": "Modernizar el portal y reducir tiempos",
                    "initiative_type": "Modernizacion",
                    "need_type": "Mejora operativa",
                    "priority": "Alta",
                    "horizon": "Rentabilizar el negocio",
                },
            }
        }
