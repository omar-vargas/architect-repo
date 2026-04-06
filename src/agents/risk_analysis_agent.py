"""Risk Analysis Agent - identifies and assesses project risks."""

import json
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.enums import RiskLevel
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.domain.state.risk_profile import Risk, RiskCategory, RiskProfile
from src.shared.utils import extract_json_from_text


class RiskAnalysisAgent(BaseAgent):
    """
    Agent responsible for risk analysis and mitigation planning.
    
    Identifies:
    - Project risks with probability and impact
    - Risk mitigation strategies
    - Contingency buffers
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "risk_analysis"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate required sections exist."""
        self._validate_section_exists(state, "solution_profile")
        self._validate_section_exists(state, "functional_scope")
        self._validate_section_exists(state, "estimation_metrics")
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "RiskAnalysisAgent.json"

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
        """Build prompts for risk analysis."""
        sol = state.solution_profile
        scope = state.functional_scope
        metrics = state.estimation_metrics
        assert sol is not None and scope is not None and metrics is not None

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                project_type=sol.project_type.value,
                complexity_level=sol.complexity_level.value,
                technical_challenges=", ".join(sol.technical_challenges or []),
                integrations_count=len(scope.integrations),
                compliance_requirements=", ".join(sol.compliance_requirements or []),
                total_effort_hours=metrics.total_with_contingency,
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
        """Update state with risk profile."""
        # Parse risks
        risks = []
        for r in data.get("risks", []):
            risk = Risk(
                risk_id=r["risk_id"],
                category=r["category"],
                title=r["title"],
                description=r["description"],
                probability=RiskLevel(r["probability"]),
                impact=RiskLevel(r["impact"]),
                mitigation_strategy=r.get("mitigation_strategy", ""),
                contingency_plan=r.get("contingency_plan", ""),
                owner=r.get("owner", ""),
                status=r.get("status", "open"),
            )
            risk.calculate_risk_score()
            risks.append(risk)

        # Parse risk categories
        categories = [
            RiskCategory(**c) for c in data.get("risk_categories", [])
        ]

        # Create risk profile
        risk_profile = RiskProfile(
            risks=risks,
            risk_categories=categories,
            risk_summary=data.get("risk_summary", ""),
            total_contingency_hours=data.get("total_contingency_hours", 0.0),
            contingency_cost=data.get("contingency_cost", 0.0),
            risk_mitigation_actions=data.get("risk_mitigation_actions", []),
            assumptions=data.get("assumptions", []),
        )

        risk_profile.calculate_top_risks()
        risk_profile.calculate_overall_risk_level()

        state.risk_profile = risk_profile
        state.confidence_scores.risk_profile = 0.75
        state.confidence_scores.update_overall()
        
        return state
