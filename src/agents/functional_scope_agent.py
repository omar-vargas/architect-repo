"""Functional Scope Agent - generates epics, features, and integrations."""

import json
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.enums import ComplexityLevel, IntegrationType
from src.domain.state.functional_scope import (
    Epic,
    Feature,
    FunctionalScope,
    Integration,
    TechnicalComponent,
)
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.shared.utils import extract_json_from_text


class FunctionalScopeAgent(BaseAgent):
    """
    Agent responsible for defining functional scope.
    
    Generates:
    - Epics with features
    - System integrations
    - Technical components
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "functional_scope"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate required sections exist."""
        self._validate_section_exists(state, "project_context")
        self._validate_section_exists(state, "solution_profile")
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "FunctionalScopeAgent.json"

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
        """Build prompts for functional scope generation."""
        ctx = state.project_context
        sol = state.solution_profile
        assert ctx is not None and sol is not None

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                project_name=ctx.project_name,
                project_type=sol.project_type.value,
                complexity_level=sol.complexity_level.value,
                requirements_summary=ctx.requirements_summary,
                business_drivers=", ".join(ctx.business_drivers),
                existing_systems=", ".join(ctx.existing_systems),
            )
        except KeyError as exc:
            raise ValueError(
                f"Placeholder missing in user_prompt_template: {exc}"
            ) from exc

        return system_prompt, user_prompt

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """Parse LLM response."""
        parsed = extract_json_from_text(raw_response)
        if parsed is None:
            raise ValueError("Could not parse JSON from response")
        return parsed

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """Update state with functional scope."""
        # Parse epics
        epics = []
        for epic_data in data.get("epics", []):
            features = [Feature(**f) for f in epic_data.get("features", [])]
            epic = Epic(
                name=epic_data["name"],
                description=epic_data["description"],
                features=features,
                complexity=ComplexityLevel(epic_data.get("complexity", "medium")),
                business_value=epic_data.get("business_value", ""),
                priority=epic_data.get("priority", 5),
            )
            epics.append(epic)

        # Parse integrations
        integrations = [
            Integration(
                system_name=i["system_name"],
                integration_type=IntegrationType(i.get("integration_type", "rest_api")),
                description=i["description"],
                complexity=ComplexityLevel(i.get("complexity", "medium")),
                data_volume=i.get("data_volume", ""),
                frequency=i.get("frequency", ""),
            )
            for i in data.get("integrations", [])
        ]

        # Parse technical components
        components = [
            TechnicalComponent(**c) for c in data.get("technical_components", [])
        ]

        # Create functional scope
        functional_scope = FunctionalScope(
            epics=epics,
            integrations=integrations,
            technical_components=components,
            scope_summary=data.get("scope_summary", ""),
            out_of_scope=data.get("out_of_scope", []),
            assumptions=data.get("assumptions", []),
        )

        functional_scope.calculate_totals()

        state.functional_scope = functional_scope
        state.confidence_scores.functional_scope = 0.80
        
        return state
