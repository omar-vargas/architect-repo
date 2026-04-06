"""
Node wrappers for agents in LangGraph workflow.

Política de errores: AgentExecutionError se traduce a error_message en el estado y el grafo
sigue (resultados parciales). Cualquier otra excepción se registra y también se expone en
error_message sin relanzar, para no abortar el compilado de LangGraph.
"""

import logging
from typing import Any

from src.agents.registry import AgentRegistry
from src.core.exceptions import AgentExecutionError
from src.orchestration.graph_state import GraphState


logger = logging.getLogger(__name__)


def create_agent_node(agent_registry: AgentRegistry, agent_name: str):
    """
    Factory function to create a node wrapper for an agent.
    
    Args:
        agent_registry: Registry containing all agents
        agent_name: Name of the agent to wrap
        
    Returns:
        Node function that executes the agent
    """
    async def agent_node(state: GraphState) -> GraphState:
        """
        Execute agent and update graph state.
        
        Args:
            state: Current graph state
            
        Returns:
            Updated graph state
        """
        logger.info(f"Executing node: {agent_name}")
        
        try:
            # Get agent from registry
            agent = agent_registry.get(agent_name)
            
            # Execute agent on estimation state
            estimation_state = state["estimation_state"]
            updated_state = await agent.execute(estimation_state)
            
            # Update graph state
            state["estimation_state"] = updated_state
            state["current_phase"] = agent_name
            state["error_message"] = None
            
            logger.info(f"Node {agent_name} completed successfully")
            
        except AgentExecutionError as e:
            logger.error(f"Node {agent_name} failed: {e}")
            state["error_message"] = str(e)
            # Don't raise - let workflow continue with partial results
        
        except Exception as e:
            logger.error(f"Unexpected error in node {agent_name}: {e}")
            state["error_message"] = f"Unexpected error: {str(e)}"
        
        return state
    
    # Set function name for better debugging
    agent_node.__name__ = f"{agent_name}_node"
    
    return agent_node


def initialization_node(state: GraphState) -> GraphState:
    """
    Initialize the estimation state from user input.
    
    Args:
        state: Initial graph state with user inputs
        
    Returns:
        State with initialized ProjectEstimationState
    """
    from src.domain.state.project_estimation_state import ProjectEstimationState
    
    logger.info("Initializing estimation state")
    
    # Create new estimation state if not present
    if "estimation_state" not in state or state["estimation_state"] is None:
        # Check if we have raw_process_input from POC endpoint
        raw_process_input = state.get("raw_process_input")
        exclude_process_ids = state.get("exclude_process_ids", [])
        
        estimation_state = ProjectEstimationState(
            estimation_id=state.get("estimation_id", ""),
            project_query=state.get("project_query", ""),
            exclude_process_ids=exclude_process_ids,
        )
        
        # If we have structured input, set it
        if raw_process_input:
            estimation_state.raw_process_input = raw_process_input
            raw_txt = raw_process_input.get("raw_text")
            if isinstance(raw_txt, str) and raw_txt.strip():
                estimation_state.raw_preventa_input = raw_txt.strip()

        state["estimation_state"] = estimation_state
    else:
        # Ensure project_query is set from graph state (e.g. when re-invoking)
        if state.get("project_query") and hasattr(state["estimation_state"], "project_query"):
            state["estimation_state"].project_query = state["project_query"]
    
    state["current_phase"] = "initialization"
    if "retry_count" not in state:
        state["retry_count"] = 0
    state["validation_passed"] = True
    state["error_message"] = None
    
    logger.info(f"Initialized estimation: {state['estimation_state'].estimation_id}")
    
    return state


def finalization_node(state: GraphState) -> GraphState:
    """
    Finalize the estimation and prepare output.
    
    Args:
        state: Final graph state
        
    Returns:
        State with finalization metadata
    """
    logger.info("Finalizing estimation")
    
    estimation_state = state["estimation_state"]
    
    # Generate final statistics
    completion = estimation_state.get_completion_percentage()
    confidence = estimation_state.confidence_scores.overall
    
    logger.info(
        f"Estimation finalized - Completion: {completion:.1f}%, "
        f"Confidence: {confidence:.2f}, ID: {estimation_state.estimation_id}"
    )
    
    state["current_phase"] = "finalized"
    
    return state
