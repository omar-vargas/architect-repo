"""Registry for agents: builds AgentRegistry and registers all agent types."""

from src.agents.cloud_architecture_agent import CloudArchitectureAgent
from src.agents.excel_aggregator_agent import ExcelAggregatorAgent
from src.agents.functional_scope_agent import FunctionalScopeAgent
from src.agents.parametric_estimation_agent import ParametricEstimationAgent
from src.agents.pattern_recommendation_agent import PatternRecommendationAgent
from src.agents.process_context_agent import ProcessContextAgent
from src.agents.project_context_agent import ProjectContextAgent
from src.agents.registry import AgentRegistry
from src.agents.requirements_structuring_agent import RequirementsStructuringAgent
from src.agents.risk_analysis_agent import RiskAnalysisAgent
from src.agents.solution_classification_agent import SolutionClassificationAgent
from src.agents.staffing_agent import StaffingAgent
from src.core.base_service_registry import BaseServiceRegistry, register_service


class AgentsRegistry(BaseServiceRegistry):
    """Registers all agents into a single AgentRegistry (singleton)."""

    @register_service
    def register_agents(self) -> None:
        """Build agent registry with all agents and register it as singleton."""
        registry = AgentRegistry()
        llm_client = self.container.get_llm_client()
        search_client = self.container.get_search_client()
        
        # Obtener configuración de OpenAI para embeddings (RAG)
        openai_settings = self.container.settings.azure_openai

        def index_names_for(agent_name: str):
            return self.container.get_agent_index_names(agent_name)

        def index_aliases_for(agent_name: str):
            return self.container.get_agent_index_aliases(agent_name)

        # Registrar RequirementsStructuringAgent (FASE 0)
        registry.register(
            RequirementsStructuringAgent(
                llm_client,
            )
        )
        
        # Registrar ProcessContextAgent (FASE A)
        registry.register(
            ProcessContextAgent(
                llm_client,
                search_client,
                index_names_for("process_context"),
                index_by_alias=index_aliases_for("process_context"),
            )
        )

        # Flujo canónico LangGraph / PoC (FASE A): ProcessContextAgent. ProjectContextAgent
        # se mantiene por compatibilidad con demos o integraciones que invoquen ese nodo por nombre.
        registry.register(
            ProjectContextAgent(
                llm_client,
                search_client,
                index_names_for("project_context"),
                index_by_alias=index_aliases_for("project_context"),
                openai_settings=openai_settings,  # Para RAG embeddings
            )
        )
        
        # Obtener servicio SQL histórico (opcional, solo si está habilitado)
        historical_sql_service = None
        import logging
        logger = logging.getLogger("AgentsRegistry")
        
        logger.info(f"[SQL SETUP] Checking if SQL is enabled: {self.container.settings.sql.enabled}")
        
        if self.container.settings.sql.enabled:
            try:
                from src.services.historical_sql_context_service import HistoricalSQLContextService
                logger.info("[SQL SETUP] Attempting to get HistoricalSQLContextService from container...")
                historical_sql_service = self.container.get(HistoricalSQLContextService)
                logger.info(f"[SQL SETUP] SUCCESS! Got service: {type(historical_sql_service)}")
            except KeyError as e:
                logger.error(f"[SQL SETUP] FAILED - KeyError: Service not registered. Error: {e}")
                logger.error("[SQL SETUP] This means SQLServicesRegistry did not register the service")
            except Exception as e:
                logger.error(f"[SQL SETUP] FAILED - Unexpected error: {type(e).__name__}: {e}")
                import traceback
                logger.error(f"[SQL SETUP] Traceback:\n{traceback.format_exc()}")
        else:
            logger.info("[SQL SETUP] SQL is disabled (DB_ENABLED=false)")
        
        logger.info(f"[SQL SETUP] Final value of historical_sql_service: {historical_sql_service}")
        logger.info(f"[SQL SETUP] Will pass to SolutionClassificationAgent: {historical_sql_service is not None}")
        
        # Registrar SolutionClassificationAgent (FASE B)
        registry.register(
            SolutionClassificationAgent(
                llm_client,
                search_client,
                index_names_for("solution_classification"),
                index_by_alias=index_aliases_for("solution_classification"),
                openai_settings=openai_settings,  # Para RAG embeddings en FASE B
                historical_sql_service=historical_sql_service,  # Contexto histórico SQL (opcional)
            )
        )
        
        # Registrar PatternRecommendationAgent (necesita índices específicos)
        global_solutions_index = self.container.settings.azure_search.extra_indices.get(
            "global_soluciones",
            "coa-soluciones-dev",
        )
        patterns_catalog_index = self.container.settings.azure_search.extra_indices.get(
            "patterns_catalog",
            "patterns-catalog",
        )
        registry.register(
            PatternRecommendationAgent(
                llm_client,
                search_client,
                index_names=[global_solutions_index, patterns_catalog_index],
                index_by_alias={
                    "global_soluciones": global_solutions_index,
                    "patterns_catalog": patterns_catalog_index,
                },
                openai_settings=openai_settings,
            )
        )
        
        registry.register(
            FunctionalScopeAgent(
                llm_client,
                search_client,
                index_names_for("functional_scope"),
                index_by_alias=index_aliases_for("functional_scope"),
            )
        )
        registry.register(
            ParametricEstimationAgent(
                llm_client,
                search_client,
                index_names_for("parametric_estimation"),
                index_by_alias=index_aliases_for("parametric_estimation"),
            )
        )
        registry.register(
            CloudArchitectureAgent(
                llm_client,
                search_client,
                index_names_for("cloud_architecture"),
                index_by_alias=index_aliases_for("cloud_architecture"),
                pricing_region=self.container.settings.app.azure_pricing_region,
                learn_docs_url=self.container.settings.app.azure_learn_docs_url,
            )
        )
        registry.register(
            StaffingAgent(
                llm_client,
                search_client,
                index_names_for("staffing"),
                index_by_alias=index_aliases_for("staffing"),
            )
        )
        registry.register(
            RiskAnalysisAgent(
                llm_client,
                search_client,
                index_names_for("risk_analysis"),
                index_by_alias=index_aliases_for("risk_analysis"),
            )
        )
        registry.register(
            ExcelAggregatorAgent(
                llm_client,
                search_client,
                index_names_for("excel_aggregator"),
                index_by_alias=index_aliases_for("excel_aggregator"),
            )
        )

        self.container.add_singleton(AgentRegistry, registry)
