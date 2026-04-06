"""LangGraph workflow builder for presales estimation.

Este módulo define el flujo canónico de orquestación del producto (HTTP PoC: POST /poc/estimate).
Otros entrypoints (p. ej. EstimationService) deben alinearse aquí si se unifica la ejecución.
"""

import logging
from typing import Any

from langgraph.graph import END, START, StateGraph

from src.agents.registry import AgentRegistry
from src.config.container import DIContainer
from src.orchestration.edges import (
    route_after_initialize,
    route_context_validation,
    route_final_validation,
)
from src.orchestration.graph_state import GraphState
from src.orchestration.nodes import (
    create_agent_node,
    finalization_node,
    initialization_node,
)
from src.orchestration.validators import validate_all_sections, validate_project_context


logger = logging.getLogger(__name__)


class EstimationGraphBuilder:
    """
    Builder for the presales estimation LangGraph workflow.
    
    Constructs a stateful graph that orchestrates 8 agents through
    a defined workflow with validation gates and retry logic.
    """

    def __init__(self, container: DIContainer):
        """
        Initialize graph builder.
        
        Args:
            container: DI container providing agent registry and services
        """
        self._container = container
        self._agent_registry = self._container.build_agent_registry()

    def build(self) -> StateGraph:
        """
        Build the complete LangGraph workflow.
        
        Returns:
            Compiled StateGraph ready for execution
        """
        logger.info("Building estimation graph workflow")
        
        # Create StateGraph
        builder = StateGraph(GraphState)
        
        # Add initialization and finalization nodes
        builder.add_node("initialize", initialization_node)
        builder.add_node("finalize", finalization_node)
        
        # Add agent nodes
        # FASE 0 (opcional): estructurar texto preventa → JSON para el resto del flujo
        builder.add_node(
            "requirements_structuring",
            create_agent_node(self._agent_registry, "requirements_structuring"),
        )
        # FASE A: Process context (RAG-only, no LLM)
        builder.add_node("process_context", create_agent_node(self._agent_registry, "process_context"))
        builder.add_node("validate_context", validate_project_context)
        
        # FASE B: Solution classification with SQL context
        builder.add_node("solution_classification", create_agent_node(self._agent_registry, "solution_classification"))
        
        # FASE C (opcional): Pattern recommendation (dual retrieval)
        builder.add_node("pattern_recommendation", create_agent_node(self._agent_registry, "pattern_recommendation"))
        
        # Remaining agents
        builder.add_node("functional_scope", create_agent_node(self._agent_registry, "functional_scope"))
        builder.add_node("parametric_estimation", create_agent_node(self._agent_registry, "parametric_estimation"))
        builder.add_node("cloud_architecture", create_agent_node(self._agent_registry, "cloud_architecture"))
        builder.add_node("staffing", create_agent_node(self._agent_registry, "staffing"))
        builder.add_node("risk_analysis", create_agent_node(self._agent_registry, "risk_analysis"))
        builder.add_node("validate_all", validate_all_sections)
        builder.add_node("excel_aggregator", create_agent_node(self._agent_registry, "excel_aggregator"))
        
        # Define workflow edges
        builder.add_edge(START, "initialize")
        builder.add_conditional_edges(
            "initialize",
            route_after_initialize,
            {
                "fase0": "requirements_structuring",
                "skip_fase0": "process_context",
            },
        )
        builder.add_edge("requirements_structuring", "process_context")
        builder.add_edge("process_context", "validate_context")
        
        builder.add_conditional_edges(
            "validate_context",
            route_context_validation,
            {
                "pass": "solution_classification",
                "retry": "process_context",  # Retry if validation fails
            }
        )
        
        # After solution classification, go to pattern recommendation
        builder.add_edge("solution_classification", "pattern_recommendation")
        
        # Sequential flow through main agents
        builder.add_edge("pattern_recommendation", "functional_scope")
        builder.add_edge("functional_scope", "parametric_estimation")
        builder.add_edge("parametric_estimation", "cloud_architecture")
        builder.add_edge("cloud_architecture", "staffing")
        builder.add_edge("staffing", "risk_analysis")
        builder.add_edge("risk_analysis", "validate_all")
        
        builder.add_conditional_edges(
            "validate_all",
            route_final_validation,
            {
                "pass": "excel_aggregator",
            }
        )
        
        builder.add_edge("excel_aggregator", "finalize")
        builder.add_edge("finalize", END)
        
        # Compile the graph
        graph = builder.compile()
        
        logger.info("Estimation graph workflow built successfully")
        
        return graph

    def get_agent_registry(self) -> AgentRegistry:
        """Get the agent registry used by this builder."""
        return self._agent_registry


def build_estimation_graph(container: DIContainer) -> StateGraph:
    """
    Convenience function to build estimation graph.
    
    Args:
        container: DI container
        
    Returns:
        Compiled StateGraph
    """
    builder = EstimationGraphBuilder(container)
    return builder.build()
