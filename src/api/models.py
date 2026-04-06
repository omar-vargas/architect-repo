"""Request and Response models for PoC estimation endpoint."""

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field

from src.domain.state.curated_context import CuratedContextChunk


class GeneralInfo(BaseModel):
    """Business context information entered by the user."""

    client_name: str = Field(default="", description="Cliente")
    business_area: str = Field(
        default="",
        description="Unidad/Area de Negocio/Area Solicitante",
    )
    strategic_manager: str = Field(
        default="",
        description="Patrocinador de negocio/Responsable estrategico",
    )
    impacted_area: str = Field(default="", description="Area Impactada")
    project_objective: str = Field(default="", description="Objetivo del Proyecto")
    initiative_type: str = Field(default="", description="Tipo Iniciativa")
    need_type: str = Field(default="", description="Tipo Necesidad")
    priority: Literal["Alta", "Media", "Baja"] = Field(
        default="Media",
        description="Prioridad de la iniciativa",
    )
    horizon: Literal[
        "Defender El negocio",
        "Rentabilizar el negocio",
        "Reinventar el negocio",
    ] = Field(
        default="Rentabilizar el negocio",
        description="Horizonte estrategico",
    )
    sector: str = Field(default="", description="Sector (opcional)")

    class Config:
        json_schema_extra = {
            "example": {
                "client_name": "Cliente Ejemplo",
                "business_area": "Unidad Digital",
                "strategic_manager": "Gerencia de Innovacion",
                "impacted_area": "Operaciones",
                "project_objective": "Reducir tiempos de atencion",
                "initiative_type": "Transformacion Digital",
                "need_type": "Optimizacion de procesos",
                "priority": "Alta",
                "horizon": "Rentabilizar el negocio",
            }
        }


class EstimateRequest(BaseModel):
    """Request model for estimation endpoint."""
    
    estimation_id: str = Field(..., description="Unique identifier for this estimation")
    
    # OPCIÓN 1: Texto plano (Fase 0)
    raw_text: Optional[str] = Field(
        None,
        description=(
            "Texto libre del preventa (activa Fase 0). En multipart, puede fusionarse con "
            "el texto extraído de archivos (pdf, docx, txt, xlsx) antes de validar."
        ),
    )
    
    # OPCIÓN 2: Campos estructurados (flujo normal, saltar Fase 0)
    project_name: Optional[str] = Field(None, description="Name of the project")
    client_name: Optional[str] = Field(None, description="Client organization name")
    sector: Optional[str] = Field(None, description="Industry sector")
    business_drivers: list[str] = Field(
        default_factory=list,
        description="Key business drivers and objectives"
    )
    technical_drivers: list[str] = Field(
        default_factory=list,
        description="Technical requirements and drivers"
    )
    constraints: list[str] = Field(
        default_factory=list,
        description="Project constraints (budget, timeline, regulatory)"
    )
    requirements_summary: str = Field(
        default="",
        description="High-level summary of requirements"
    )
    existing_systems: list[str] = Field(
        default_factory=list,
        description="Existing systems to integrate with or replace"
    )
    expected_scale: str = Field(
        default="",
        description="Expected system scale (users, data volume, etc.)"
    )
    general_info: Optional["GeneralInfo"] = Field(
        default=None,
        description="Business context table captured in frontend",
    )
    exclude_process_id: Optional[str] = Field(
        default=None,
        description="Process ID to exclude from retrieval to avoid leakage in evaluation mode",
    )
    exclude_process_ids: list[str] = Field(
        default_factory=list,
        description="Optional list of process IDs to exclude from retrieval",
    )
    
   

    def validate_input(self) -> tuple[bool, str]:
        """Valida que el request tenga o raw_text o campos estructurados."""
        if not self.general_info:
            return False, "general_info is required"

        if self.raw_text:
            if len(self.raw_text.strip()) < 50:
                return False, "raw_text must be at least 50 characters"
            return True, "valid"
        
        # Si no hay raw_text, validar campos estructurados
        if not self.project_name:
            return False, "project_name is required when raw_text is not provided"
        if not self.client_name and not self.general_info.client_name:
            return False, "client_name is required when raw_text is not provided"
        
        return True, "valid"

    class Config:
        json_schema_extra = {
            "example": {
                "estimation_id": "EST-2024-001",
                "project_name": "Healthcare Portal Modernization",
                "client_name": "Regional Health Authority",
                "sector": "healthcare",
                "business_drivers": [
                    "Improve patient engagement",
                    "Reduce administrative overhead"
                ],
                "technical_drivers": [
                    "Cloud-native architecture",
                    "Mobile-first design"
                ],
                "constraints": [
                    "12-month timeline",
                    "$2M budget cap"
                ],
                "requirements_summary": "Modernize legacy patient portal with mobile support",
                "existing_systems": ["Legacy EMR", "Billing system"],
                "expected_scale": "50,000 patients, 500 healthcare staff",
                "general_info": {
                    "client_name": "Regional Health Authority",
                    "business_area": "Direccion de TI",
                    "strategic_manager": "Patrocinador Digital",
                    "impacted_area": "Atencion al paciente",
                    "project_objective": "Modernizar el portal y reducir tiempos",
                    "initiative_type": "Modernizacion",
                    "need_type": "Mejora operativa",
                    "priority": "Alta",
                    "horizon": "Rentabilizar el negocio"
                }
            }
        }

class ArchitecturePatternResponse(BaseModel):
    """Architecture pattern in response."""
    pattern_name: str
    description: str
    rationale: str


class TechnologyStackResponse(BaseModel):
    """Technology stack in response."""
    frontend: list[str] = Field(default_factory=list)
    backend: list[str] = Field(default_factory=list)
    database: list[str] = Field(default_factory=list)
    infrastructure: list[str] = Field(default_factory=list)
    integration: list[str] = Field(default_factory=list)
    devops: list[str] = Field(default_factory=list)


class SolutionProfileResponse(BaseModel):
    """Solution profile in response."""
    project_type: str = Field(..., description="Project type (normalized)")
    complexity_level: str = Field(..., description="Complexity level (normalized)")
    pattern_id: Optional[str] = Field(
        default=None,
        description="Recommended canonical pattern id if available",
    )
    architecture_patterns: list[ArchitecturePatternResponse] = Field(default_factory=list)
    technology_stack: TechnologyStackResponse
    solution_summary: str = Field(default="")
    key_differentiators: list[str] = Field(default_factory=list)
    technical_challenges: list[str] = Field(default_factory=list)
    compliance_requirements: list[str] = Field(default_factory=list)
    scalability_considerations: str = Field(default="")
    gaps: list[dict[str, str]] = Field(
        default_factory=list,
        description="Missing key information captured explicitly",
    )


class ConfidenceScoresResponse(BaseModel):
    """Confidence scores in response."""
    overall: float = Field(0.0, ge=0.0, le=1.0, description="Overall confidence score")
    project_context: float = Field(0.0, ge=0.0, le=1.0, description="Project context confidence")
    solution_profile: float = Field(0.0, ge=0.0, le=1.0, description="Solution profile confidence")
    functional_scope: float = Field(0.0, ge=0.0, le=1.0, description="Functional scope confidence")
    estimation_metrics: float = Field(0.0, ge=0.0, le=1.0, description="Estimation metrics confidence")
    cloud_architecture: float = Field(0.0, ge=0.0, le=1.0, description="Cloud architecture confidence")
    staffing_plan: float = Field(0.0, ge=0.0, le=1.0, description="Staffing plan confidence")
    risk_profile: float = Field(0.0, ge=0.0, le=1.0, description="Risk profile confidence")


# Mismo modelo que dominio; nombre histórico para esquemas OpenAPI / lectores del código.
CuratedChunkResponse = CuratedContextChunk


class EstimateResponse(BaseModel):
    """Response model for estimation endpoint."""
    
    estimation_id: str = Field(..., description="Unique identifier for this estimation")
    solution_profile: SolutionProfileResponse
    confidence_scores: ConfidenceScoresResponse
    curated_context: Optional[list[CuratedChunkResponse]] = Field(
        None,
        description="Curated context chunks (optional, for debugging)"
    )
    workbook_json: Optional[dict[str, Any]] = Field(
        None,
        description="Excel workbook structure (optional)"
    )
    recommendation_bundle: Optional[dict[str, Any]] = Field(
        None,
        description="Dual recommendation output (optional)"
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Non-blocking warnings generated during the flow"
    )
    retrieval_confidence: Optional[float] = Field(
        default=None,
        description="Retrieval confidence from Fase A (for evaluation/debug)",
    )
    search_query_used: Optional[str] = Field(
        default=None,
        description="Query used for retrieval in Fase A (for evaluation/debug)",
    )
    processes_analyzed: list[str] = Field(
        default_factory=list,
        description="Process IDs analyzed by Fase A (for evaluation/debug)",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "estimation_id": "EST-2024-001",
                "solution_profile": {
                    "project_type": "web_application",
                    "complexity_level": "medium",
                    "architecture_patterns": [
                        {
                            "pattern_name": "Microservices",
                            "description": "Service-oriented architecture",
                            "rationale": "Scalability and maintainability"
                        }
                    ],
                    "technology_stack": {
                        "frontend": ["React", "TypeScript"],
                        "backend": ["Node.js", "Express"],
                        "database": ["PostgreSQL"],
                        "infrastructure": ["Azure App Service"],
                        "integration": ["REST APIs"],
                        "devops": ["Azure DevOps"]
                    },
                    "solution_summary": "Modern web application with microservices",
                    "key_differentiators": ["Real-time updates", "Mobile responsive"],
                    "technical_challenges": ["Legacy system integration"],
                    "compliance_requirements": ["HIPAA"],
                    "scalability_considerations": "Horizontal scaling with load balancing"
                },
                "confidence_scores": {
                    "solution_profile": 0.85
                }
            }
        }
