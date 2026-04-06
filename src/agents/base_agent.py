"""Base agent abstract class."""

import hashlib
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Optional

from src.core.exceptions import AgentExecutionError, AgentValidationError
from src.core.interfaces.llm_interface import LLMInterface
from src.core.interfaces.search_interface import SearchInterface
from src.core.types import MetadataDict
from src.domain.state.audit_trail import AgentExecution
from src.domain.state.project_estimation_state import ProjectEstimationState


class BaseAgent(ABC):
    """
    Abstract base class for all agents in the system.
    
    Provides common functionality:
    - State validation
    - Audit trail emission
    - Error handling
    - Logging
    
    Subclasses must implement:
    - _build_prompt: Construct LLM prompt from state
    - _parse_response: Parse LLM response into structured data
    - _update_state: Update state with agent results
    """

    def __init__(
        self,
        llm_client: LLMInterface,
        search_client: Any = None,
        index_names: Optional[list[str]] = None,
        index_by_alias: Optional[dict[str, str]] = None,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Args:
            llm_client: Cliente LLM
            search_client: Cliente que tiene semantic_search(index_name, query, ...). Un solo cliente para todos los índices.
            index_names: Lista de nombres de índice que usa este agente (ej. ["contratos-historicos", "epm-documents"]). 1 o más.
            index_by_alias: Mapa alias -> nombre real de índice (ej. {"contratos": "contratos-historicos", "pliegos": "epm-documents"}). Opcional.
            logger: Logger opcional
        """
        self._llm_client = llm_client
        self._search_client = search_client
        self._index_names = index_names or []
        self._index_by_alias = index_by_alias or {}
        self._logger = logger or logging.getLogger(self.__class__.__name__)

    def primary_index(self) -> Optional[str]:
        """Primer índice configurado para este agente. None si no tiene ninguno."""
        return self._index_names[0] if self._index_names else None

    def index_at(self, i: int) -> Optional[str]:
        """Índice en la posición i (0 = primero). None si no existe."""
        if i < 0 or i >= len(self._index_names):
            return None
        return self._index_names[i]

    def index_by_alias(self, alias: str) -> Optional[str]:
        """
        Nombre real del índice asociado al alias (ej. "contratos" -> "contratos-historicos").
        Configurado en .env con AZURE_SEARCH_AGENT_INDEX_ALIASES. None si el alias no existe.

        Uso en el agente (estilo alias por índice, como AclaracionesServices con
        adendas_search_client, aclaraciones_search_client, etc.):
          contratos_index = self.index_by_alias("contratos")
          if contratos_index and self._search_client:
              results = await self._search_client.semantic_search(index_name=contratos_index, ...)
        """
        return self._index_by_alias.get(alias)

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the unique name identifier for this agent."""
        ...

    @abstractmethod
    def validate_input(self, state: ProjectEstimationState) -> bool:
        """
        Validate that input state has required sections.
        
        Args:
            state: Current state
            
        Returns:
            True if valid
            
        Raises:
            AgentValidationError: If validation fails
        """
        ...

    @abstractmethod
    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        """
        Build system and user prompts from current state.
        
        Args:
            state: Current state
            
        Returns:
            Tuple of (system_prompt, user_prompt)
        """
        ...

    @abstractmethod
    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """
        Parse LLM response into structured data.
        
        Args:
            raw_response: Raw LLM response text
            
        Returns:
            Parsed data dictionary
            
        Raises:
            ValueError: If response cannot be parsed
        """
        ...

    @abstractmethod
    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """
        Update state with agent results.
        
        Args:
            state: Current state
            data: Parsed agent results
            
        Returns:
            Updated state
        """
        ...

    async def execute(self, state: ProjectEstimationState) -> ProjectEstimationState:
        """
        Execute the agent's logic on the current state.
        
        This is the main entry point orchestrating:
        1. Input validation
        2. Prompt building
        3. LLM invocation
        4. Response parsing
        5. State update
        6. Audit trail emission
        
        Args:
            state: Current project estimation state
            
        Returns:
            Updated project estimation state
            
        Raises:
            AgentExecutionError: If execution fails
            AgentValidationError: If input validation fails
        """
        execution_start = datetime.utcnow()
        input_hash = self._hash_state(state)

        try:
            self._logger.info(f"Agent '{self.name}' starting execution")

            # Step 1: Validate input
            self.validate_input(state)

            # Step 2: Build prompts
            system_prompt, user_prompt = await self._build_prompt(state)

            # Step 3: Call LLM
            metadata: MetadataDict = {
                "agent_name": self.name,
                "execution_start": execution_start.isoformat(),
            }
            raw_response = await self._llm_client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.2,
                metadata=metadata,
            )

            # Step 4: Parse response
            parsed_data = self._parse_response(raw_response)

            # Step 5: Update state
            updated_state = self._update_state(state, parsed_data)

            # Step 6: Emit audit trail
            execution_end = datetime.utcnow()
            output_hash = self._hash_state(updated_state)
            
            execution_record = AgentExecution(
                agent_name=self.name,
                started_at=execution_start,
                completed_at=execution_end,
                status="success",
                input_hash=input_hash,
                output_hash=output_hash,
                metadata={
                    "execution_time_ms": (execution_end - execution_start).total_seconds() * 1000,
                    "data_keys": list(parsed_data.keys()),
                },
            )

            updated_state.audit_trail.add_execution(execution_record)
            updated_state.update_timestamp()

            self._logger.info(f"Agent '{self.name}' completed successfully")
            return updated_state

        except AgentValidationError:
            # Re-raise validation errors as-is
            raise

        except Exception as e:
            self._logger.error(f"Agent '{self.name}' execution failed: {str(e)}")
            
            # Record failed execution
            execution_record = AgentExecution(
                agent_name=self.name,
                started_at=execution_start,
                completed_at=datetime.utcnow(),
                status="failed",
                input_hash=input_hash,
                output_hash=input_hash,  # No change on failure
                metadata={"error_type": type(e).__name__},
                error_message=str(e),
            )
            state.audit_trail.add_execution(execution_record)
            
            raise AgentExecutionError(
                agent_name=self.name, message=str(e), original_error=e
            )

    def _emit_trace(self, metadata: MetadataDict) -> None:
        """
        Emit trace metadata for observability.
        
        Args:
            metadata: Trace metadata dictionary
        """
        # Placeholder for future tracing integration
        # Could integrate with OpenTelemetry, Azure Monitor, etc.
        self._logger.debug(f"Trace metadata: {metadata}")

    def _hash_state(self, state: ProjectEstimationState) -> str:
        """
        Generate hash of state for audit trail.
        
        Args:
            state: State to hash
            
        Returns:
            SHA-256 hash hex string
        """
        try:
            state_json = state.model_dump_json(exclude={"audit_trail", "last_updated"})
            return hashlib.sha256(state_json.encode()).hexdigest()[:16]
        except Exception as e:
            self._logger.warning(f"Could not hash state: {e}")
            return "hash-failed"

    def _validate_section_exists(
        self, state: ProjectEstimationState, section_name: str
    ) -> None:
        """
        Helper to validate that a required state section exists.
        
        Args:
            state: Current state
            section_name: Name of the section to check
            
        Raises:
            AgentValidationError: If section is missing
        """
        section = getattr(state, section_name, None)
        if section is None:
            raise AgentValidationError(
                agent_name=self.name,
                validation_message=f"Required section '{section_name}' is missing",
            )
