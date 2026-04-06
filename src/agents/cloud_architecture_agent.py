"""Cloud Architecture Agent - designs Azure architecture and estimates costs."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from src.agents.base_agent import BaseAgent
from src.core.exceptions import AgentExecutionError, AgentValidationError
from src.core.types import MetadataDict
from src.domain.enums import AzureServiceCategory
from src.domain.state.cloud_architecture import (
    AzureService,
    CloudArchitecture,
    MonitoringConfig,
    NetworkingConfig,
    SecurityConfig,
)
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.infrastructure.azure_retail_prices_client import (
    DEFAULT_SERVICES_TO_QUERY,
    get_pricing_context,
)
from src.infrastructure.learn_docs_client import fetch_learn_docs_context
from src.domain.state.audit_trail import AgentExecution
from src.shared.utils import extract_json_from_text

# Definiciones de tools en formato OpenAI (solo el objeto "function": name, description, parameters)
CLOUD_ARCH_TOOLS: list[dict[str, Any]] = [
    {
        "name": "get_azure_retail_prices",
        "description": "Get current Azure retail pricing (USD) for one or more services in a given region. Use this to base cost estimates on real rates.",
        "parameters": {
            "type": "object",
            "properties": {
                "service_names": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of Azure service names to get prices for (e.g. 'Virtual Machines', 'Azure Cognitive Search').",
                },
                "region": {"type": "string", "description": "Azure region code (e.g. eastus, westeurope)."},
            },
            "required": ["service_names", "region"],
        },
    },
    {
        "name": "fetch_learn_docs",
        "description": "Fetch documentation from a Microsoft Learn URL to get usage, best practices and configuration guidance.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full URL of the Microsoft Learn documentation page."},
            },
            "required": ["url"],
        },
    },
]


class CloudArchitectureAgent(BaseAgent):
    """
    Agent responsible for Azure cloud architecture design.
    
    Uses:
    - Azure Retail Prices API como calculadora de precios (contexto real de precios).
    - URL opcional de MS Learn para contexto de uso de tecnologías.
    
    Recommends:
    - Azure services and SKUs
    - Networking, security, monitoring
    - Cost estimates (basados en API de precios cuando está disponible)
    """

    def __init__(
        self,
        llm_client,
        search_client=None,
        index_names=None,
        index_by_alias=None,
        *,
        pricing_region: str = "eastus",
        learn_docs_url: Optional[str] = None,
        logger: Optional[logging.Logger] = None,
    ):
        super().__init__(llm_client, search_client, index_names, index_by_alias=index_by_alias, logger=logger)
        self._pricing_region = pricing_region
        self._learn_docs_url = learn_docs_url

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "cloud_architecture"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate required sections exist."""
        self._validate_section_exists(state, "solution_profile")
        self._validate_section_exists(state, "functional_scope")
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "CloudArchitectureAgent.json"

    @staticmethod
    def _required_prompt_keys() -> tuple[str, ...]:
        """Required keys in prompt configuration JSON."""
        return (
            "system_prompt",
            "system_prompt_tools_suffix",
            "user_prompt_template",
            "pricing_unavailable_text",
            "learn_docs_section_header",
            "final_instruction",
        )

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

    async def _tool_executor(self, tool_name: str, arguments: dict[str, Any]) -> str:
        """Ejecuta una tool por nombre; usado por complete_with_tools."""
        try:
            if tool_name == "get_azure_retail_prices":
                services = arguments.get("service_names") or DEFAULT_SERVICES_TO_QUERY
                region = arguments.get("region") or self._pricing_region
                if isinstance(services, str):
                    services = [s.strip() for s in services.split(",")]
                return await get_pricing_context(services, region=region)
            if tool_name == "fetch_learn_docs":
                url = arguments.get("url") or self._learn_docs_url or ""
                if not url:
                    return "No documentation URL provided."
                return await fetch_learn_docs_context(url, max_chars=4000)
        except Exception as e:
            self._logger.warning("Tool %s failed: %s", tool_name, e)
            return f"Error: {e}"
        return "Unknown tool."

    async def _build_prompt(
        self, state: ProjectEstimationState, *, use_tools: bool = False
    ) -> tuple[str, str]:
        """Build prompts for cloud architecture design. Si use_tools=True no pre-fetch; el modelo usará tools."""
        sol = state.solution_profile
        scope = state.functional_scope
        ctx = state.project_context
        assert sol is not None and scope is not None and ctx is not None

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]
        if use_tools:
            system_prompt += f"\n\n{prompt_config['system_prompt_tools_suffix']}"

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                project_name=ctx.project_name,
                project_type=sol.project_type.value,
                complexity_level=sol.complexity_level.value,
                expected_scale=ctx.expected_scale,
                frontend_stack=", ".join(sol.technology_stack.frontend),
                backend_stack=", ".join(sol.technology_stack.backend),
                integrations_count=len(scope.integrations),
                compliance_requirements=", ".join(sol.compliance_requirements),
            )
        except KeyError as exc:
            raise ValueError(
                f"Placeholder missing in user_prompt_template: {exc}"
            ) from exc

        if not use_tools:
            # Pre-fetch contexto de precios y Learn como antes
            try:
                pricing_text = await get_pricing_context(
                    DEFAULT_SERVICES_TO_QUERY,
                    region=self._pricing_region,
                )
                user_prompt += f"\n\n{pricing_text}"
            except Exception as e:
                self._logger.warning("Pricing context fetch failed: %s", e)
                user_prompt += f"\n\n{prompt_config['pricing_unavailable_text']}"
            if self._learn_docs_url:
                try:
                    learn_text = await fetch_learn_docs_context(self._learn_docs_url, max_chars=4000)
                    if learn_text:
                        user_prompt += f"\n\n{prompt_config['learn_docs_section_header']}\n{learn_text}"
                except Exception as e:
                    self._logger.warning("Learn docs fetch failed: %s", e)

        user_prompt += f"\n\n{prompt_config['final_instruction']}"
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
        """Update state with cloud architecture."""
        # Parse Azure services (category puede venir como string o lista del LLM)
        def _norm_category(raw: Any) -> AzureServiceCategory:
            if raw is None:
                raw = "compute"
            if isinstance(raw, list) and raw:
                raw = raw[0]
            try:
                return AzureServiceCategory(str(raw).strip().lower())
            except ValueError:
                return AzureServiceCategory.compute

        services = [
            AzureService(
                service_name=s["service_name"],
                category=_norm_category(s.get("category")),
                sku_tier=s.get("sku_tier", "Standard"),
                description=s["description"],
                justification=s.get("justification", ""),
                estimated_monthly_cost=s.get("estimated_monthly_cost", 0.0),
                scaling_strategy=s.get("scaling_strategy", ""),
            )
            for s in data.get("azure_services", [])
        ]

        # Parse configurations
        networking = NetworkingConfig(**data.get("networking", {}))
        security = SecurityConfig(**data.get("security", {}))
        monitoring = MonitoringConfig(**data.get("monitoring", {}))

        # Create cloud architecture
        architecture = CloudArchitecture(
            azure_services=services,
            networking=networking,
            security=security,
            monitoring=monitoring,
            architecture_summary=data.get("architecture_summary", ""),
            deployment_model=data.get("deployment_model", ""),
            disaster_recovery=data.get("disaster_recovery", ""),
            cost_optimization_opportunities=data.get("cost_optimization_opportunities", []),
            scalability_approach=data.get("scalability_approach", ""),
        )

        architecture.calculate_total_cost()

        state.cloud_architecture = architecture
        state.confidence_scores.cloud_architecture = 0.75

        return state

    async def execute(
        self,
        state: ProjectEstimationState,
        *,
        tool_calls_used: Optional[list[tuple[str, dict[str, Any]]]] = None,
    ) -> ProjectEstimationState:
        """Execute con tools cuando el cliente soporta complete_with_tools; si no, flujo estándar.
        Si se pasa tool_calls_used (lista), se rellenará con (nombre_tool, argumentos) por cada invocación.
        """
        execution_start = datetime.utcnow()
        input_hash = self._hash_state(state)

        try:
            self._logger.info("Agent '%s' starting execution", self.name)
            self.validate_input(state)

            use_tools = hasattr(self._llm_client, "complete_with_tools")
            system_prompt, user_prompt = await self._build_prompt(state, use_tools=use_tools)

            metadata: MetadataDict = {
                "agent_name": self.name,
                "execution_start": execution_start.isoformat(),
            }
            if use_tools:
                raw_response = await self._llm_client.complete_with_tools(
                    system_prompt,
                    user_prompt,
                    tools=CLOUD_ARCH_TOOLS,
                    tool_executor=self._tool_executor,
                    temperature=0.2,
                    tool_calls_used=tool_calls_used,
                )
            else:
                raw_response = await self._llm_client.complete(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=0.2,
                    metadata=metadata,
                )

            parsed_data = self._parse_response(raw_response)
            updated_state = self._update_state(state, parsed_data)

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
            self._logger.info("Agent '%s' completed successfully", self.name)
            return updated_state

        except AgentValidationError:
            raise
        except Exception as e:
            self._logger.error("Agent '%s' execution failed: %s", self.name, e)
            execution_record = AgentExecution(
                agent_name=self.name,
                started_at=execution_start,
                completed_at=datetime.utcnow(),
                status="failed",
                input_hash=input_hash,
                output_hash=input_hash,
                metadata={"error_type": type(e).__name__},
                error_message=str(e),
            )
            state.audit_trail.add_execution(execution_record)
            raise AgentExecutionError(self.name, str(e), original_error=e) from e

