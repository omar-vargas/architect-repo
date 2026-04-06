"""Solution Classification Agent — clasificación, FASE B (RAG curado) y workbook JSON."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

from openai import AsyncAzureOpenAI

from src.agents.base_agent import BaseAgent
from src.agents.solution_classification_parse import parse_solution_classification_response
from src.agents.solution_classification_prompt import build_classification_prompts
from src.agents.solution_classification_retrieval import FaseBRetrievalHelper
from src.agents.solution_classification_state import apply_solution_classification_to_state
from src.domain.state.project_estimation_state import ProjectEstimationState


class SolutionClassificationAgent(BaseAgent):
    """
    Clasifica tipo de solución y complejidad con contexto curado (FASE B) y genera workbook JSON.
    La lógica extensa vive en módulos colaboradores (retrieval, workbook, prompt, parse, state).
    """

    def __init__(
        self,
        llm_client: Any,
        search_client: Any = None,
        index_names: Optional[list[str]] = None,
        index_by_alias: Optional[dict[str, str]] = None,
        logger: Optional[logging.Logger] = None,
        openai_settings: Any = None,
        historical_sql_service: Any = None,
    ) -> None:
        super().__init__(llm_client, search_client, index_names, index_by_alias, logger)

        self._openai_settings = openai_settings
        if openai_settings:
            self._openai_client = AsyncAzureOpenAI(
                api_key=openai_settings.api_key,
                api_version=openai_settings.embedding_api_version,
                azure_endpoint=openai_settings.endpoint,
            )
            self._embedding_deployment = openai_settings.embedding_deployment_name
        else:
            self._openai_client = None
            self._embedding_deployment = None

        self._fase_b = FaseBRetrievalHelper(
            logger=self._logger,
            search_client=search_client,
            openai_client=self._openai_client,
            embedding_deployment=self._embedding_deployment,
            historical_sql_service=historical_sql_service,
            primary_index_name=self.primary_index(),
        )

        if historical_sql_service:
            self._logger.info(
                "[AGENT INIT] Historical SQL service injected: %s",
                type(historical_sql_service),
            )
        else:
            self._logger.warning(
                "[AGENT INIT] Historical SQL service not injected (DB_ENABLED / registry)."
            )

    @property
    def name(self) -> str:
        return "solution_classification"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        self._validate_section_exists(state, "project_context")
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        return (
            Path(__file__).resolve().parent.parent
            / "prompts_agent"
            / "SolutionClassificationAgent.json"
        )

    @staticmethod
    def _required_prompt_keys() -> tuple[str, ...]:
        return (
            "system_prompt",
            "user_prompt_template",
            "historical_context_section_template",
        )

    def _load_prompt_config(self) -> dict[str, str]:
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
            raise ValueError(
                f"Prompt file {prompt_path} has missing/invalid keys: {', '.join(missing_or_invalid)}"
            )
        return config

    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        prompt_config = self._load_prompt_config()
        return await build_classification_prompts(
            state, prompt_config, self._fase_b, self._logger
        )

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        return parse_solution_classification_response(raw_response, self._logger)

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        return apply_solution_classification_to_state(state, data, self._logger)
