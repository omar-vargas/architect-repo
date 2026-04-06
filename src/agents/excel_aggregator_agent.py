"""Excel Variable Aggregator Agent - consolidates all outputs into Excel variables."""

import json
from pathlib import Path
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.state.project_estimation_state import ProjectEstimationState


class ExcelAggregatorAgent(BaseAgent):
    """
    Agent responsible for aggregating all estimation data into Excel variables.
    
    This is the final agent that:
    - Validates all sections are complete
    - Consolidates data into flat structure
    - Prepares variables for Excel export
    - Generates executive summary
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "excel_aggregator"

    @staticmethod
    def _default_system_prompt() -> str:
        """Fallback prompt used when JSON prompt file is unavailable or invalid."""
        return """You are an executive summarizer creating a concise estimation summary.

Generate JSON with:
- executive_summary: string (3-5 paragraphs covering: project overview, solution approach, key metrics, timeline, costs, risks)
- key_assumptions: array of strings (top 5-7 critical assumptions)
- success_factors: array of strings (critical success factors)
- next_steps: array of strings (recommended next steps)
- confidence_assessment: string (overall confidence assessment)

Be concise, clear, and executive-friendly."""

    @staticmethod
    def _default_user_prompt() -> str:
        """Fallback user prompt template with runtime placeholders."""
        return """Estimation Variables:
{variables_json}

Project Completion: {completion_percentage}%
Overall Confidence: {overall_confidence}

Generate executive summary and key takeaways for this presales estimation."""

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "ExcelAggregatorAgent.json"

    def _load_prompt_config(self) -> dict[str, Any] | None:
        """
        Load prompt configuration from JSON file.

        Expected schema:
        {
          "system_prompt": "<prompt text>",
          "user_prompt": "<template with {variables_json}, {completion_percentage}, {overall_confidence}>"
        }
        """
        prompt_path = self._prompt_file_path()

        try:
            with prompt_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except FileNotFoundError:
            self._logger.warning(
                f"Prompt file not found at {prompt_path}. Using default prompts."
            )
            return None
        except json.JSONDecodeError as exc:
            self._logger.warning(
                f"Invalid JSON in prompt file {prompt_path}: {exc}. Using default prompts."
            )
            return None
        except OSError as exc:
            self._logger.warning(
                f"Could not read prompt file {prompt_path}: {exc}. Using default prompts."
            )
            return None

        if not isinstance(data, dict):
            self._logger.warning(
                f"Prompt file {prompt_path} must contain a JSON object. Using default prompts."
            )
            return None

        return data

    def _get_prompt_text(
        self, prompt_config: dict[str, Any] | None, key: str, default_value: str
    ) -> str:
        """Get a prompt field from config with validation and fallback."""
        if prompt_config is None:
            return default_value

        value = prompt_config.get(key)
        if not isinstance(value, str) or not value.strip():
            self._logger.warning(
                f"Prompt config is missing non-empty '{key}'. Using default value for '{key}'."
            )
            return default_value
        return value

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate all sections exist."""
        missing = state.get_missing_sections()
        if missing:
            self._logger.warning(f"Some sections missing: {missing}. Proceeding anyway.")
        return True

    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        """Build prompts for final aggregation and summary."""
        prompt_config = self._load_prompt_config()
        system_prompt = self._get_prompt_text(
            prompt_config, "system_prompt", self._default_system_prompt()
        )
        user_prompt_template = self._get_prompt_text(
            prompt_config, "user_prompt", self._default_user_prompt()
        )

        # Build comprehensive context
        variables = state.to_excel_variables()
        variables_json = json.dumps(variables, indent=2, default=str)
        completion_percentage = f"{state.get_completion_percentage():.1f}"
        overall_confidence = f"{state.confidence_scores.overall:.2f}"

        try:
            user_prompt = user_prompt_template.format(
                variables_json=variables_json,
                completion_percentage=completion_percentage,
                overall_confidence=overall_confidence,
            )
        except KeyError as exc:
            self._logger.warning(
                f"Missing placeholder in user_prompt template: {exc}. Using default user prompt."
            )
            user_prompt = self._default_user_prompt().format(
                variables_json=variables_json,
                completion_percentage=completion_percentage,
                overall_confidence=overall_confidence,
            )
        except ValueError as exc:
            self._logger.warning(
                f"Invalid user_prompt template format: {exc}. Using default user prompt."
            )
            user_prompt = self._default_user_prompt().format(
                variables_json=variables_json,
                completion_percentage=completion_percentage,
                overall_confidence=overall_confidence,
            )

        return system_prompt, user_prompt

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """Parse LLM response."""
        from src.shared.utils import extract_json_from_text
        parsed = extract_json_from_text(raw_response)
        if parsed is None:
            # If can't parse JSON, treat entire response as executive summary
            return {
                "executive_summary": raw_response,
                "key_assumptions": [],
                "success_factors": [],
                "next_steps": [],
                "confidence_assessment": "See detailed sections",
            }
        return parsed

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """Update state with aggregated data (stored in audit metadata)."""
        # Store aggregation metadata in audit trail
        import uuid
        if not state.estimation_id:
            state.estimation_id = f"EST-{uuid.uuid4().hex[:8].upper()}"

        # The final state already has all sections populated
        # This agent just validates and adds summary metadata
        self._logger.info(
            f"Estimation complete. ID: {state.estimation_id}, "
            f"Completion: {state.get_completion_percentage():.1f}%, "
            f"Confidence: {state.confidence_scores.overall:.2f}"
        )

        return state
