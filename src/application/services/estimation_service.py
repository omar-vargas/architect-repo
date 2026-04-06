"""Main application service for presales estimation."""

import logging
from typing import Any, Optional

from src.application.dto.estimation_request import EstimationRequest, EstimationResponse
from src.application.services.validation_service import ValidationService
from src.config.container import DIContainer
from src.core.exceptions import OrchestrationError
from src.orchestration.graph_builder import build_estimation_graph
from src.orchestration.graph_state import GraphState


class EstimationService:
    """
    Main application service for presales estimation.
    
    Orchestrates the complete estimation workflow:
    1. Initialize LangGraph workflow
    2. Execute agent pipeline
    3. Validate results
    4. Return structured response
    """

    def __init__(
        self,
        container: DIContainer,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize estimation service.
        
        Args:
            container: DI container
            logger: Optional logger
        """
        self._container = container
        self._logger = logger or logging.getLogger(self.__class__.__name__)
        self._validation_service = ValidationService(logger=self._logger)
        
        # Build LangGraph workflow
        self._logger.info("Building estimation graph...")
        self._graph = build_estimation_graph(container)
        self._logger.info("Estimation graph ready")

    async def estimate(self, request: EstimationRequest) -> EstimationResponse:
        """
        Execute complete presales estimation workflow.
        
        Args:
            request: Estimation request with project query
            
        Returns:
            Estimation response with results
            
        Raises:
            OrchestrationError: If workflow execution fails
        """
        self._logger.info(f"Starting estimation for query: '{request.project_query}'")
        
        try:
            # Initialize graph state
            from src.domain.state.project_estimation_state import ProjectEstimationState
            
            initial_state: GraphState = {
                "estimation_state": ProjectEstimationState(
                    estimation_id=request.estimation_id or ""
                ),
                "project_query": request.project_query,
                "estimation_id": request.estimation_id,
                "current_phase": "pending",
                "retry_count": 0,
                "error_message": None,
                "validation_passed": True,
            }

            # Execute graph workflow
            self._logger.info("Executing LangGraph workflow...")
            final_state = await self._graph.ainvoke(initial_state)
            
            # Extract estimation state
            estimation_state = final_state["estimation_state"]
            
            # Generate response
            response = EstimationResponse(
                estimation_id=estimation_state.estimation_id,
                completion_percentage=estimation_state.get_completion_percentage(),
                overall_confidence=estimation_state.confidence_scores.overall,
                excel_variables=estimation_state.to_excel_variables(),
                missing_sections=estimation_state.get_missing_sections(),
                success=estimation_state.is_complete(),
                error_message=final_state.get("error_message"),
            )

            self._logger.info(
                f"Estimation completed - ID: {response.estimation_id}, "
                f"Success: {response.success}, "
                f"Confidence: {response.overall_confidence:.2f}"
            )
            
            return response

        except Exception as e:
            self._logger.error(f"Estimation failed: {e}")
            raise OrchestrationError(f"Estimation workflow failed: {e}")

    async def validate_estimation(
        self, estimation_id: str
    ) -> dict[str, Any]:
        """
        Validate an estimation (placeholder for future implementation).
        
        Args:
            estimation_id: ID of estimation to validate
            
        Returns:
            Validation report
        """
        # In a real implementation, this would load state from storage
        # For POC, this is a placeholder
        self._logger.info(f"Validation requested for: {estimation_id}")
        return {
            "estimation_id": estimation_id,
            "message": "Validation not implemented (POC)"
        }

    def get_status(self) -> dict[str, any]:
        """
        Get service status and health check.
        
        Returns:
            Status dictionary
        """
        return {
            "service": "EstimationService",
            "status": "ready",
            "graph_compiled": self._graph is not None,
            "settings": {
                "log_level": self._container.settings.app.log_level,
                "tracing_enabled": self._container.settings.app.enable_tracing,
            }
        }
