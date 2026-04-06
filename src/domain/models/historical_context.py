"""Modelos de dominio para contexto histórico de SQL."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class HistoricalProject(BaseModel):
    """Proyecto histórico encontrado en SQL."""
    
    project_id: int
    client_name: str
    project_name: str
    sector: Optional[str] = None
    project_type: Optional[str] = None
    complexity_level: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    total_effort_hours: Optional[float] = None
    team_size: Optional[int] = None
    similarity_score: float = Field(
        default=0.0,
        description="Similarity score from matching (0.0-1.0)"
    )
    match_reason: str = Field(
        default="",
        description="Explanation of why this project matched"
    )


class ComponentRecord(BaseModel):
    """Registro de componente técnico."""
    
    component_id: int
    project_id: int
    component_name: str
    component_type: Optional[str] = None
    technology: Optional[str] = None
    description: Optional[str] = None
    effort_hours: Optional[float] = None


class EffortByPhaseRecord(BaseModel):
    """Registro de esfuerzo por fase."""
    
    effort_phase_id: int
    project_id: int
    phase_name: str
    phase_order: Optional[int] = None
    duration_weeks: Optional[float] = None
    effort_hours: Optional[float] = None
    deliverables: Optional[str] = None


class EffortByRoleRecord(BaseModel):
    """Registro de esfuerzo por rol."""
    
    effort_role_id: int
    project_id: int
    role_name: str
    seniority: Optional[str] = None
    quantity: Optional[int] = None
    dedication: Optional[float] = None
    duration_weeks: Optional[float] = None
    effort_hours: Optional[float] = None


class TeamContextRecord(BaseModel):
    """Registro de contexto de equipo."""
    
    team_context_id: int
    project_id: int
    context_type: Optional[str] = None
    context_key: Optional[str] = None
    context_value: Optional[str] = None
    notes: Optional[str] = None


class HistoricalContext(BaseModel):
    """Contexto histórico consolidado desde SQL."""
    
    found: bool = Field(
        default=False,
        description="Indica si se encontró match en SQL"
    )
    search_client_name: str = Field(
        default="",
        description="Nombre de cliente buscado"
    )
    search_project_name: str = Field(
        default="",
        description="Nombre de proyecto buscado"
    )
    matched_projects: list[HistoricalProject] = Field(
        default_factory=list,
        description="Proyectos similares encontrados (ordenados por score)"
    )
    components: list[ComponentRecord] = Field(
        default_factory=list,
        description="Componentes técnicos de proyectos similares"
    )
    effort_by_phase: list[EffortByPhaseRecord] = Field(
        default_factory=list,
        description="Esfuerzo por fase de proyectos similares"
    )
    effort_by_role: list[EffortByRoleRecord] = Field(
        default_factory=list,
        description="Esfuerzo por rol de proyectos similares"
    )
    team_context: list[TeamContextRecord] = Field(
        default_factory=list,
        description="Contexto de equipo de proyectos similares"
    )
    
    def to_summary(self) -> dict[str, Any]:
        """Genera resumen para logging."""
        return {
            "found": self.found,
            "search_client_name": self.search_client_name,
            "search_project_name": self.search_project_name,
            "matched_projects_count": len(self.matched_projects),
            "components_count": len(self.components),
            "effort_phases_count": len(self.effort_by_phase),
            "effort_roles_count": len(self.effort_by_role),
            "team_context_count": len(self.team_context)
        }
    
    def to_prompt_context(self) -> str:
        """Convierte el contexto histórico a texto para el prompt del LLM."""
        if not self.found:
            return ""
        
        lines = []
        lines.append("=== CONTEXTO HISTÓRICO (PROYECTOS SIMILARES EN SQL) ===\n")
        
        # Proyectos similares
        if self.matched_projects:
            lines.append(f"Se encontraron {len(self.matched_projects)} proyecto(s) similar(es):\n")
            for i, proj in enumerate(self.matched_projects[:3], 1):  # Top 3
                lines.append(f"{i}. {proj.client_name} - {proj.project_name}")
                lines.append(f"   Tipo: {proj.project_type or 'N/A'}, Complejidad: {proj.complexity_level or 'N/A'}")
                lines.append(f"   Esfuerzo total: {proj.total_effort_hours or 0:.0f} horas, Equipo: {proj.team_size or 0} personas")
                lines.append(f"   Similitud: {proj.similarity_score:.2f}, Razón: {proj.match_reason}\n")
        
        # Componentes técnicos más frecuentes
        if self.components:
            lines.append(f"\nComponentes técnicos encontrados ({len(self.components)} total):")
            # Agrupar por tipo y tecnología
            tech_count: dict[str, int] = {}
            for comp in self.components:
                key = f"{comp.component_type or 'General'} - {comp.technology or 'N/A'}"
                tech_count[key] = tech_count.get(key, 0) + 1
            # Top 10 tecnologías
            sorted_tech = sorted(tech_count.items(), key=lambda x: x[1], reverse=True)
            for tech, count in sorted_tech[:10]:
                lines.append(f"  - {tech} (usado en {count} componente(s))")
            lines.append("")
        
        # Fases de implementación
        if self.effort_by_phase:
            lines.append(f"\nFases de implementación típicas ({len(self.effort_by_phase)} registros):")
            # Agrupar por fase
            phase_data: dict[str, dict[str, Any]] = {}
            for phase in self.effort_by_phase:
                if phase.phase_name not in phase_data:
                    phase_data[phase.phase_name] = {
                        "count": 0,
                        "total_weeks": 0.0,
                        "total_hours": 0.0
                    }
                phase_data[phase.phase_name]["count"] += 1
                phase_data[phase.phase_name]["total_weeks"] += phase.duration_weeks or 0
                phase_data[phase.phase_name]["total_hours"] += phase.effort_hours or 0
            
            # Promedio por fase
            for phase_name, data in sorted(phase_data.items()):
                avg_weeks = data["total_weeks"] / data["count"] if data["count"] > 0 else 0
                avg_hours = data["total_hours"] / data["count"] if data["count"] > 0 else 0
                lines.append(f"  - {phase_name}: ~{avg_weeks:.1f} semanas, ~{avg_hours:.0f} horas (promedio de {data['count']} proyecto(s))")
            lines.append("")
        
        # Roles de equipo
        if self.effort_by_role:
            lines.append(f"\nRoles de equipo típicos ({len(self.effort_by_role)} registros):")
            # Agrupar por rol
            role_data: dict[str, dict[str, Any]] = {}
            for role in self.effort_by_role:
                key = f"{role.role_name} ({role.seniority or 'N/A'})"
                if key not in role_data:
                    role_data[key] = {
                        "count": 0,
                        "total_quantity": 0,
                        "total_dedication": 0.0,
                        "total_weeks": 0.0
                    }
                role_data[key]["count"] += 1
                role_data[key]["total_quantity"] += role.quantity or 0
                role_data[key]["total_dedication"] += role.dedication or 0
                role_data[key]["total_weeks"] += role.duration_weeks or 0
            
            # Top 15 roles más frecuentes
            sorted_roles = sorted(role_data.items(), key=lambda x: x[1]["count"], reverse=True)
            for role_key, data in sorted_roles[:15]:
                avg_qty = data["total_quantity"] / data["count"] if data["count"] > 0 else 0
                avg_ded = data["total_dedication"] / data["count"] if data["count"] > 0 else 0
                avg_weeks = data["total_weeks"] / data["count"] if data["count"] > 0 else 0
                lines.append(f"  - {role_key}: ~{avg_qty:.1f} persona(s), ~{avg_ded:.0%} dedicación, ~{avg_weeks:.1f} semanas")
            lines.append("")
        
        lines.append("\nUsa este contexto histórico para mejorar la precisión de:")
        lines.append("- Servicios Azure recomendados (basado en componentes)")
        lines.append("- Estimación funcional (basado en esfuerzo histórico)")
        lines.append("- Estrategia de implementación (basado en fases)")
        lines.append("- Plan de equipo (basado en roles y dedicación)")
        lines.append("\nSi el contexto histórico contradice el contexto RAG, prioriza RAG (más específico).")
        lines.append("Si el contexto histórico complementa RAG, úsalo para enriquecer estimaciones.")
        
        return "\n".join(lines)
