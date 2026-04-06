"""Parametric Estimation Agent - calculates effort hours using coefficients."""

import json
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.enums import ProjectPhase
from src.domain.state.estimation_metrics import (
    EffortBreakdown,
    EstimationMetrics,
    ParametricCoefficients,
)
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.shared.utils import extract_json_from_text


class ParametricEstimationAgent(BaseAgent):
    """
    Agent responsible for parametric effort estimation.
    
    Calculates effort hours using:
    - Story points
    - Complexity multipliers
    - Integration complexity
    - Technology risk factors
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "parametric_estimation"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate required sections exist."""
        self._validate_section_exists(state, "solution_profile")
        self._validate_section_exists(state, "functional_scope")
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "ParametricEstimationAgent.json"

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
        """Build prompts for effort estimation."""
        sol = state.solution_profile
        scope = state.functional_scope
        assert sol is not None and scope is not None

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                project_type=sol.project_type.value,
                complexity_level=sol.complexity_level.value,
                total_story_points=scope.total_story_points,
                total_feature_count=scope.total_feature_count,
                integration_count=len(scope.integrations),
                technical_components_count=len(scope.technical_components),
                technical_challenges=", ".join(sol.technical_challenges),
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
        """Update state with estimation metrics."""
        # Parse coefficients
        coeff_data = data.get("parametric_coefficients", {})
        coefficients = ParametricCoefficients(
            complexity_multiplier=coeff_data.get("complexity_multiplier", 1.0),
            integration_multiplier=coeff_data.get("integration_multiplier", 1.0),
            technology_risk_multiplier=coeff_data.get("technology_risk_multiplier", 1.0),
            team_experience_multiplier=coeff_data.get("team_experience_multiplier", 1.0),
            testing_overhead=coeff_data.get("testing_overhead", 0.25),
            requirements_overhead=coeff_data.get("requirements_overhead", 0.15),
            deployment_overhead=coeff_data.get("deployment_overhead", 0.10),
        )

        # Parse effort breakdown
        breakdown_data = data.get("effort_breakdown", {})
        by_phase_data = breakdown_data.get("by_phase", {})
        by_phase = {
            ProjectPhase(k): v for k, v in by_phase_data.items() if k in [p.value for p in ProjectPhase]
        }
        
        effort_breakdown = EffortBreakdown(
            by_phase=by_phase,
            by_role=breakdown_data.get("by_role", {}),
        )

        # Create estimation metrics
        metrics = EstimationMetrics(
            total_effort_hours=data.get("total_effort_hours", 0.0),
            effort_breakdown=effort_breakdown,
            parametric_coefficients=coefficients,
            complexity_factor=coefficients.complexity_multiplier,
            base_effort_hours=data.get("base_effort_hours", 0.0),
            contingency_percentage=data.get("contingency_percentage", 0.15),
            estimation_method=data.get("estimation_method", "parametric"),
            assumptions=data.get("assumptions", []),
        )

        metrics.calculate_contingency()
        metrics.calculate_confidence_interval()

        state.estimation_metrics = metrics
        state.confidence_scores.estimation_metrics = 0.75
        
        return state
