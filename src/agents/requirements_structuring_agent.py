"""
Agente para estructurar requerimientos en texto plano a formato JSON.

Este agente (Fase 0) toma el texto libre del preventa y lo estructura
en el formato requerido por los siguientes agentes del flujo.
"""

import json
import logging
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.core.exceptions import AgentValidationError
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.infrastructure.azure_openai_client import AzureOpenAIClient

logger = logging.getLogger(__name__)


class RequirementsStructuringAgent(BaseAgent):
    """
    Agente que estructura requerimientos en texto plano a JSON.
    
    FASE 0: Convierte el input del preventa (texto libre) en un formato
    estructurado que puedan consumir los agentes posteriores.
    """
    
    def __init__(
        self,
        llm_client: AzureOpenAIClient,
    ):
        super().__init__(llm_client=llm_client)
        self._llm = llm_client
    
    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "requirements_structuring"
    
    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Valida que exista el texto plano del preventa."""
        if not state.raw_preventa_input:
            raise AgentValidationError(
                self.name,
                "raw_preventa_input is required for requirements structuring",
            )

        if not isinstance(state.raw_preventa_input, str) or len(state.raw_preventa_input.strip()) < 50:
            raise AgentValidationError(
                self.name,
                "raw_preventa_input must be a non-empty string with at least 50 characters",
            )

        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "RequirementsStructuringAgent.json"

    @staticmethod
    def _required_prompt_keys() -> tuple[str, ...]:
        """Required keys in prompt configuration JSON."""
        return ("system_prompt", "user_prompt_template")

    def _load_prompt_config(self) -> dict[str, str]:
        """Load and validate prompt config from JSON file."""
        prompt_path = self._prompt_file_path()

        try:
            with prompt_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError as exc:
            raise ValueError(f"Prompt file not found: {prompt_path}") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in prompt file {prompt_path}: {exc}") from exc
        except OSError as exc:
            raise ValueError(f"Could not read prompt file {prompt_path}: {exc}") from exc

        if not isinstance(data, dict):
            raise ValueError(f"Prompt file {prompt_path} must contain a JSON object.")

        config: dict[str, str] = {}
        missing_or_invalid: list[str] = []
        for key in self._required_prompt_keys():
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                config[key] = value
            else:
                missing_or_invalid.append(key)

        if missing_or_invalid:
            missing_str = ", ".join(missing_or_invalid)
            raise ValueError(
                f"Prompt file {prompt_path} has missing/invalid keys: {missing_str}"
            )

        return config
    
    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        """Construye el prompt para estructurar el requerimiento."""
        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                raw_preventa_input=state.raw_preventa_input,
            )
        except KeyError as exc:
            raise ValueError(
                f"Placeholder missing in user_prompt_template: {exc}"
            ) from exc

        return system_prompt, user_prompt
    
    def _parse_response(self, response: str) -> dict[str, Any]:
        """Parsea la respuesta JSON del LLM."""
        import re
        
        # Limpiar la respuesta (por si el LLM agrego markdown)
        response = response.strip()
        
        # Extraer JSON si esta envuelto en markdown code blocks
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
        if json_match:
            response = json_match.group(1)
        
        # Remover posible texto antes/despues del JSON
        json_match = re.search(r'(\{.*\})', response, re.DOTALL)
        if json_match:
            response = json_match.group(1)
        
        try:
            structured_data = json.loads(response)
            
            # Validar campos requeridos
            required_fields = [
                "project_name", "client_name", "sector",
                "business_drivers", "technical_drivers", "constraints",
                "requirements_summary", "existing_systems", "expected_scale"
            ]
            
            for field in required_fields:
                if field not in structured_data:
                    logger.warning(f"Missing field '{field}' in structured output, using default")
                    if field in ["business_drivers", "technical_drivers", "constraints", "existing_systems"]:
                        structured_data[field] = []
                    else:
                        structured_data[field] = "No especificado"
            
            # Validar tipos
            for list_field in ["business_drivers", "technical_drivers", "constraints", "existing_systems"]:
                if not isinstance(structured_data[list_field], list):
                    structured_data[list_field] = [str(structured_data[list_field])]
            
            logger.info(f"Structured data parsed successfully with {len(structured_data)} fields")
            return structured_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from LLM response: {e}")
            logger.debug(f"Response was: {response[:500]}")
            raise ValueError(f"Failed to parse structured data from LLM: {e}")
    
    def _update_state(
        self,
        state: ProjectEstimationState,
        response: dict[str, Any]
    ) -> ProjectEstimationState:
        """Actualiza el estado con los datos estructurados."""
        
        # El response ya viene parseado por el BaseAgent
        structured_data = response
        incoming_general_info: dict[str, Any] = {}
        if isinstance(state.raw_process_input, dict):
            raw_general_info = state.raw_process_input.get("general_info")
            if isinstance(raw_general_info, dict):
                incoming_general_info = raw_general_info

        # Agregar estimation_id si no existe
        if "estimation_id" not in structured_data:
            # Generar ID desde el project_name y client_name
            project_slug = structured_data.get("project_name", "PROJECT")[:30].upper().replace(" ", "-")
            client_slug = structured_data.get("client_name", "CLIENT")[:20].upper().replace(" ", "-")
            structured_data["estimation_id"] = f"{client_slug}-{project_slug}"

        # Preservar contexto de negocio enviado desde frontend en modo texto plano.
        if incoming_general_info and "general_info" not in structured_data:
            structured_data["general_info"] = incoming_general_info
            if not structured_data.get("client_name"):
                structured_data["client_name"] = incoming_general_info.get("client_name", "")
        
        # Guardar en state.raw_process_input (que luego usa ProcessContextAgent)
        state.raw_process_input = structured_data
        
        # Actualizar project_query con el project_name o requirements_summary
        if not state.project_query or state.project_query == "":
            state.project_query = (
                structured_data.get("project_name", "") or 
                structured_data.get("requirements_summary", "") or 
                "Proyecto no especificado"
            )
        
        # Tambien actualizar el estimation_id en el estado principal
        if not state.estimation_id or state.estimation_id == "unknown":
            state.estimation_id = structured_data["estimation_id"]
        
        logger.info(
            f"Requirements structured successfully: "
            f"project='{structured_data.get('project_name', 'N/A')}', "
            f"client='{structured_data.get('client_name', 'N/A')}', "
            f"drivers={len(structured_data.get('business_drivers', []))}+{len(structured_data.get('technical_drivers', []))}"
        )
        
        return state

