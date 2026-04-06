"""Estimation Flow - orchestrates agents for PoC estimation endpoint."""

import logging
from typing import Any, Optional

from src.agents.requirements_structuring_agent import RequirementsStructuringAgent
from src.agents.process_context_agent import ProcessContextAgent
from src.agents.pattern_recommendation_agent import PatternRecommendationAgent
from src.agents.solution_classification_agent import SolutionClassificationAgent
from src.api.models import (
    ConfidenceScoresResponse,
    EstimateRequest,
    EstimateResponse,
    SolutionProfileResponse,
)
from src.domain.state.project_estimation_state import ProjectEstimationState


logger = logging.getLogger(__name__)


def normalize_enum_value(value: Any, prefix: str = "") -> str:
    """
    Normaliza valores de enum eliminando prefijos y convirtiendo a lowercase.
    
    Args:
        value: Valor a normalizar
        prefix: Prefijo a eliminar (e.g. "ProjectType.", "ComplexityLevel.")
        
    Returns:
        Valor normalizado
    """
    value_str = str(value)
    if prefix and value_str.startswith(prefix):
        value_str = value_str.replace(prefix, "")
    # Convertir a snake_case si es necesario
    # ProjectType.AI_ML_SOLUTION -> ai_ml_solution
    # ComplexityLevel.HIGH -> high
    return value_str.lower()


def normalize_solution_profile(data: dict[str, Any]) -> dict[str, Any]:
    """
    Normaliza solution_profile eliminando prefijos de enums.
    
    Args:
        data: Solution profile data
        
    Returns:
        Normalized solution profile
    """
    normalized = dict(data)
    
    # Normalizar project_type
    if "project_type" in normalized:
        normalized["project_type"] = normalize_enum_value(
            normalized["project_type"],
            "ProjectType."
        )
    
    # Normalizar complexity_level
    if "complexity_level" in normalized:
        normalized["complexity_level"] = normalize_enum_value(
            normalized["complexity_level"],
            "ComplexityLevel."
        )
    
    # Asegurar que architecture_patterns sea lista de dicts
    if "architecture_patterns" in normalized:
        patterns = normalized["architecture_patterns"]
        if patterns and hasattr(patterns[0], '__dict__'):
            # Convertir objetos Pydantic a dicts
            normalized["architecture_patterns"] = [
                {
                    "pattern_name": p.pattern_name,
                    "description": p.description,
                    "rationale": p.rationale
                }
                for p in patterns
            ]
    
    # Asegurar que technology_stack sea dict plano
    if "technology_stack" in normalized:
        ts = normalized["technology_stack"]
        if hasattr(ts, '__dict__'):
            normalized["technology_stack"] = {
                "frontend": ts.frontend or [],
                "backend": ts.backend or [],
                "database": ts.database or [],
                "infrastructure": ts.infrastructure or [],
                "integration": ts.integration or [],
                "devops": ts.devops or [],
            }
    
    return normalized


def build_estimate_response(
    state: ProjectEstimationState,
    *,
    estimation_id: Optional[str] = None,
) -> EstimateResponse:
    """
    Construye EstimateResponse tipado desde el estado de dominio (sin dicts sueltos ni type: ignore).

    Args:
        state: Estado tras el flujo de agentes.
        estimation_id: Si se indica, sustituye al id del estado (p. ej. petición HTTP vs estado interno).
    """
    sp = state.solution_profile
    if sp is None:
        raise ValueError("solution_profile is required to build EstimateResponse")

    solution_profile_data = {
        "project_type": str(
            sp.project_type.value if hasattr(sp.project_type, "value") else sp.project_type
        ),
        "complexity_level": str(
            sp.complexity_level.value
            if hasattr(sp.complexity_level, "value")
            else sp.complexity_level
        ),
        "pattern_id": sp.pattern_id,
        "architecture_patterns": [
            {
                "pattern_name": p.pattern_name,
                "description": p.description,
                "rationale": p.rationale,
            }
            for p in sp.architecture_patterns
        ],
        "technology_stack": {
            "frontend": sp.technology_stack.frontend,
            "backend": sp.technology_stack.backend,
            "database": sp.technology_stack.database,
            "infrastructure": sp.technology_stack.infrastructure,
            "integration": sp.technology_stack.integration,
            "devops": sp.technology_stack.devops,
        },
        "solution_summary": sp.solution_summary,
        "key_differentiators": sp.key_differentiators,
        "technical_challenges": sp.technical_challenges,
        "compliance_requirements": sp.compliance_requirements,
        "scalability_considerations": sp.scalability_considerations,
        "gaps": sp.gaps,
    }
    solution_profile_data = normalize_solution_profile(solution_profile_data)

    cs = state.confidence_scores
    eid = estimation_id if estimation_id is not None else state.estimation_id
    return EstimateResponse(
        estimation_id=eid,
        solution_profile=SolutionProfileResponse.model_validate(solution_profile_data),
        confidence_scores=ConfidenceScoresResponse(
            overall=cs.overall,
            project_context=cs.project_context,
            solution_profile=cs.solution_profile,
            functional_scope=cs.functional_scope,
            estimation_metrics=cs.estimation_metrics,
            cloud_architecture=cs.cloud_architecture,
            staffing_plan=cs.staffing_plan,
            risk_profile=cs.risk_profile,
        ),
        curated_context=state.curated_context,
        workbook_json=state.workbook_json if state.workbook_json is not None else {},
        recommendation_bundle=state.recommendation_bundle,
        warnings=list(state.recommendation_warnings),
        retrieval_confidence=(
            state.project_context.retrieval_confidence if state.project_context else None
        ),
        search_query_used=(
            state.project_context.search_query_used if state.project_context else None
        ),
        processes_analyzed=(
            state.project_context.processes_analyzed if state.project_context else []
        ),
    )


def create_initial_state(request: EstimateRequest) -> ProjectEstimationState:
    """
    Crea estado inicial desde request.
    
    Args:
        request: Estimation request
        
    Returns:
        Initial state
    """
    exclude_process_ids = []
    if request.exclude_process_id:
        exclude_process_ids.append(request.exclude_process_id)
    if request.exclude_process_ids:
        exclude_process_ids.extend(request.exclude_process_ids)
    # Deduplicate while preserving order
    exclude_process_ids = list(dict.fromkeys([x for x in exclude_process_ids if x]))

    state = ProjectEstimationState(
        estimation_id=request.estimation_id,
        project_query=request.requirements_summary or request.project_name or "Proyecto a estimar",
        exclude_process_ids=exclude_process_ids,
    )
    state.raw_process_input = request.model_dump()
    
    # Si el request tiene raw_text (Fase 0), guardarlo
    if hasattr(request, 'raw_text') and request.raw_text:
        state.raw_preventa_input = request.raw_text
    
    return state


class EstimationFlow:
    """
    Orchestrator para flujo de estimación PoC.
    
    Ejecuta secuencialmente:
    0. RequirementsStructuringAgent (FASE 0 - opcional): Estructura texto plano
    1. ProcessContextAgent (FASE A): Construye project_context
    2. SolutionClassificationAgent (FASE B): Clasifica y genera Excel
    """

    def __init__(
        self,
        requirements_structuring_agent: Optional[RequirementsStructuringAgent],
        process_context_agent: ProcessContextAgent,
        solution_classification_agent: SolutionClassificationAgent,
        pattern_recommendation_agent: Optional[PatternRecommendationAgent] = None,
        enable_dual_recommendation: bool = False,
    ):
        """
        Initialize flow.
        
        Args:
            requirements_structuring_agent: Agent for FASE 0 (optional)
            process_context_agent: Agent for FASE A
            solution_classification_agent: Agent for FASE B
            pattern_recommendation_agent: Agent for dual recommendation (optional)
            enable_dual_recommendation: Feature flag for dual recommendation stage
        """
        self.requirements_structuring_agent = requirements_structuring_agent
        self.process_context_agent = process_context_agent
        self.solution_classification_agent = solution_classification_agent
        self.pattern_recommendation_agent = pattern_recommendation_agent
        self.enable_dual_recommendation = enable_dual_recommendation
        self.logger = logger

    async def execute(self, request: EstimateRequest) -> EstimateResponse:
        """
        Ejecuta flujo completo.
        
        Args:
            request: Estimation request
            
        Returns:
            Estimation response
            
        Raises:
            ValueError: Si falla la ejecución
        """
        self.logger.info(f"Starting estimation flow for: {request.estimation_id}")
        
        # Crear estado inicial
        state = create_initial_state(request)
        
        # FASE 0 (opcional): Estructurar texto plano del preventa
        if state.raw_preventa_input and self.requirements_structuring_agent:
            self.logger.info("FASE 0: Executing RequirementsStructuringAgent...")
            self.logger.info(f"FASE 0: Input length: {len(state.raw_preventa_input)} characters")
            
            state = await self.requirements_structuring_agent.execute(state)
            
            if not state.raw_process_input:
                raise ValueError("RequirementsStructuringAgent failed to structure requirements")
            
            self.logger.info(
                f"FASE 0: Requirements structured successfully - "
                f"project='{state.raw_process_input.get('project_name', 'N/A')}', "
                f"client='{state.raw_process_input.get('client_name', 'N/A')}'"
            )
        elif state.raw_preventa_input and not self.requirements_structuring_agent:
            self.logger.warning(
                "FASE 0: raw_preventa_input provided but RequirementsStructuringAgent not available. "
                "Skipping Fase 0."
            )
        
        # FASE A: Construir project_context
        self.logger.info("FASE A: Executing ProcessContextAgent...")
        state = await self.process_context_agent.execute(state)
        
        if not state.project_context:
            raise ValueError("ProcessContextAgent failed to create project_context")
        
        self.logger.info(f"FASE A: project_context created for '{state.project_context.project_name}'")
        
        # FASE B: Clasificar y generar Excel
        self.logger.info("FASE B: Executing SolutionClassificationAgent...")
        state = await self.solution_classification_agent.execute(state)
        
        if not state.solution_profile:
            raise ValueError("SolutionClassificationAgent failed to create solution_profile")
        
        self.logger.info(
            f"FASE B: solution_profile created "
            f"(type={state.solution_profile.project_type}, "
            f"complexity={state.solution_profile.complexity_level})"
        )

        # FASE C (opcional): recomendación dual con índice global + catálogo
        if self.enable_dual_recommendation and self.pattern_recommendation_agent:
            self.logger.info("FASE C: Executing PatternRecommendationAgent...")
            state = await self.pattern_recommendation_agent.execute(state)
            if state.recommendation_bundle:
                self.logger.info("FASE C: recommendation_bundle created successfully")
            elif state.recommendation_warnings:
                self.logger.warning(
                    "FASE C: recommendation skipped with warnings: %s",
                    "; ".join(state.recommendation_warnings),
                )
        else:
            self.logger.info("FASE C: dual recommendation disabled by feature flag")
        
        # Construir respuesta
        return build_estimate_response(state)
