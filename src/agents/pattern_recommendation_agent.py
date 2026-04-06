"""Pattern Recommendation Agent - dual retrieval over global solutions and pattern catalog."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizedQuery
from openai import AsyncAzureOpenAI

from src.agents.base_agent import BaseAgent
from src.core.exceptions import AgentValidationError
from src.core.interfaces.search_interface import SearchResult
from src.domain.state.audit_trail import AgentExecution
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.infrastructure.azure_search_service import MultiIndexSearchClient
from src.shared.utils import extract_json_from_text

VALID_LAYERS = {"app", "infra", "data", "integration", "security", "effort"}
VALID_PRIORITIES = {"high", "medium", "low"}


class PatternRecommendationAgent(BaseAgent):
    """
    Builds a recommendation bundle using dual retrieval:
    - Global solutions index
    - Patterns catalog index
    """

    def __init__(
        self,
        llm_client,
        search_client: Any = None,
        index_names: Optional[list[str]] = None,
        index_by_alias: Optional[dict[str, str]] = None,
        logger: Optional[Any] = None,
        openai_settings: Optional[Any] = None,
    ):
        super().__init__(llm_client, search_client, index_names, index_by_alias, logger)

        self._global_solutions_index = (
            self.index_by_alias("global_soluciones")
            or self.index_by_alias("global_solutions")
            or (index_names[0] if index_names and len(index_names) > 0 else "coa-soluciones-dev")
        )
        self._patterns_catalog_index = (
            self.index_by_alias("patterns_catalog")
            or self.index_by_alias("patterns")
            or (index_names[1] if index_names and len(index_names) > 1 else "patterns-catalog")
        )
        self._search_clients: dict[str, SearchClient] = {}  # solo ruta legacy (no MultiIndex)

        self._openai_client = None
        self._embedding_deployment = None
        if openai_settings:
            self._openai_client = AsyncAzureOpenAI(
                api_key=openai_settings.api_key,
                api_version=openai_settings.embedding_api_version,
                azure_endpoint=openai_settings.endpoint,
            )
            self._embedding_deployment = openai_settings.embedding_deployment_name

    @property
    def name(self) -> str:
        return "pattern_recommendation"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        if state.project_context is None:
            raise AgentValidationError(
                agent_name=self.name,
                validation_message="Project context is required for pattern recommendation",
            )
        if state.solution_profile is None:
            raise AgentValidationError(
                agent_name=self.name,
                validation_message="Solution profile is required for pattern recommendation",
            )
        return True

    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        return "", ""

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        parsed = extract_json_from_text(raw_response)
        if parsed is None:
            raise ValueError("Could not parse JSON from LLM response")
        return parsed

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        state.recommendation_bundle = data
        return state

    def _append_warning(self, state: ProjectEstimationState, message: str) -> None:
        state.recommendation_warnings.append(message)
        self._logger.warning(message)

    def _build_recommendation_query(self, state: ProjectEstimationState) -> str:
        ctx = state.project_context
        sp = state.solution_profile
        assert ctx is not None
        assert sp is not None

        parts = [
            ctx.project_name,
            ctx.sector,
            ctx.requirements_summary,
            " ".join(ctx.business_drivers),
            " ".join(ctx.technical_drivers),
            " ".join(ctx.constraints),
            str(sp.project_type.value if hasattr(sp.project_type, "value") else sp.project_type),
            str(sp.complexity_level.value if hasattr(sp.complexity_level, "value") else sp.complexity_level),
            sp.solution_summary,
        ]
        query = " ".join(p.strip() for p in parts if isinstance(p, str) and p.strip())
        return query or state.project_query or state.estimation_id or "architectural recommendation"

    async def _generate_embedding(self, query: str) -> Optional[list[float]]:
        if not self._openai_client or not self._embedding_deployment:
            return None
        try:
            response = await self._openai_client.embeddings.create(
                input=query,
                model=self._embedding_deployment,
            )
            return response.data[0].embedding
        except Exception as e:
            self._logger.warning("PatternRecommendationAgent: embedding generation failed: %s", e)
            return None

    def _get_search_index_client(self, index_name: str) -> Optional[SearchClient]:
        if index_name in self._search_clients:
            return self._search_clients[index_name]

        if not self._search_client:
            return None

        # Intentar obtener endpoint y api_key de MultiIndexSearchClient
        endpoint = None
        api_key = None
        
        if hasattr(self._search_client, "_endpoint"):
            endpoint = self._search_client._endpoint
        elif hasattr(self._search_client, "_settings"):
            endpoint = getattr(self._search_client._settings, "endpoint", None)
        
        if hasattr(self._search_client, "_api_key"):
            api_key = self._search_client._api_key
        elif hasattr(self._search_client, "_settings"):
            api_key = getattr(self._search_client._settings, "api_key", None)
        
        if not endpoint or not api_key:
            return None

        client = SearchClient(
            endpoint=endpoint,
            index_name=index_name,
            credential=AzureKeyCredential(api_key),
        )
        self._search_clients[index_name] = client
        return client

    @staticmethod
    def _search_result_to_row(r: SearchResult) -> dict[str, Any]:
        """Adapta SearchResult del dominio al dict que esperan _map_*_candidates."""
        meta = dict(r.metadata or {})
        row: dict[str, Any] = {
            "id": r.document_id,
            "@search.score": r.score,
            "chunk_text": r.content,
            "summary_text": r.content or meta.get("summary_text"),
            **meta,
        }
        return row

    async def _query_index(
        self,
        *,
        index_name: str,
        vector_field: str,
        query_text: str,
        embedding: Optional[list[float]],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        self._logger.info("query a %s", index_name)

        if isinstance(self._search_client, MultiIndexSearchClient):
            return await self._query_index_multi(
                index_name=index_name,
                vector_field=vector_field,
                query_text=query_text,
                embedding=embedding,
                top_k=top_k,
            )

        return await self._query_index_legacy(
            index_name=index_name,
            vector_field=vector_field,
            query_text=query_text,
            embedding=embedding,
            top_k=top_k,
        )

    async def _query_index_multi(
        self,
        *,
        index_name: str,
        vector_field: str,
        query_text: str,
        embedding: Optional[list[float]],
        top_k: int,
    ) -> list[dict[str, Any]]:
        client = self._search_client
        assert isinstance(client, MultiIndexSearchClient)
        try:
            if embedding:
                try:
                    vector_results = await client.vector_only_search(
                        index_name=index_name,
                        vector=embedding,
                        top_k=top_k,
                        filter_expression=None,
                        vector_field=vector_field,
                    )
                    if vector_results:
                        return [self._search_result_to_row(r) for r in vector_results]
                except Exception as e:
                    self._logger.warning(
                        "PatternRecommendationAgent: vector query failed for %s (%s), fallback to semantic",
                        index_name,
                        e,
                    )
            text_results = await client.semantic_search(
                index_name=index_name,
                query=query_text,
                top_k=top_k,
                filters=None,
            )
            return [self._search_result_to_row(r) for r in text_results]
        except Exception as e:
            self._logger.warning("PatternRecommendationAgent: search failed for %s: %s", index_name, e)
            return []

    async def _query_index_legacy(
        self,
        *,
        index_name: str,
        vector_field: str,
        query_text: str,
        embedding: Optional[list[float]],
        top_k: int,
    ) -> list[dict[str, Any]]:
        client = self._get_search_index_client(index_name)
        if client is None:
            self._logger.warning("PatternRecommendationAgent: no search client available for %s", index_name)
            return []

        if embedding:
            try:
                vector_query = VectorizedQuery(
                    vector=embedding,
                    k_nearest_neighbors=top_k,
                    fields=vector_field,
                )
                vector_results = await client.search(
                    search_text=None,
                    vector_queries=[vector_query],
                    top=top_k,
                )
                docs = []
                async for row in vector_results:
                    docs.append(dict(row))
                if docs:
                    return docs
            except Exception as e:
                self._logger.warning(
                    "PatternRecommendationAgent: vector query failed for %s (%s), fallback to semantic/text",
                    index_name,
                    e,
                )

        try:
            text_results = await client.search(
                search_text=query_text,
                top=top_k,
            )
            docs = []
            async for row in text_results:
                docs.append(dict(row))
            return docs
        except Exception as e:
            self._logger.warning("PatternRecommendationAgent: text query failed for %s: %s", index_name, e)
            return []

    @staticmethod
    def _normalize_score(raw_score: Any) -> float:
        try:
            score = float(raw_score or 0.0)
        except Exception:
            return 0.0
        if score > 1:
            score = score / 100.0
        return min(1.0, max(0.0, score))

    def _map_solution_candidates(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        mapped = []
        for row in rows:
            solution_id = str(row.get("solution_id") or row.get("id") or "").strip()
            if not solution_id:
                continue
            mapped.append(
                {
                    "solution_id": solution_id,
                    "process_id": str(row.get("process_id", "")),
                    "score": self._normalize_score(row.get("@search.score", 0.0)),
                    "summary": str(row.get("summary_text") or row.get("chunk_text") or ""),
                    "source_refs": row.get("source_refs", []) if isinstance(row.get("source_refs"), list) else [],
                }
            )
        return mapped

    def _map_pattern_candidates(self, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        mapped = []
        for row in rows:
            pattern_id = str(row.get("pattern_id") or row.get("id") or "").strip()
            if not pattern_id:
                continue
            mapped.append(
                {
                    "pattern_id": pattern_id,
                    "pattern_name": str(row.get("pattern_name") or ""),
                    "description": str(row.get("description") or ""),
                    "capabilities": row.get("capabilities", []) if isinstance(row.get("capabilities"), list) else [],
                    "score": self._normalize_score(row.get("@search.score", 0.0)),
                }
            )
        return mapped

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "PatternRecommendationAgent.json"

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

    def _build_llm_prompts(
        self,
        state: ProjectEstimationState,
        solutions: list[dict[str, Any]],
        patterns: list[dict[str, Any]],
    ) -> tuple[str, str]:
        ctx = state.project_context
        sp = state.solution_profile
        assert ctx is not None
        assert sp is not None

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        solutions_json = json.dumps(solutions, indent=2, ensure_ascii=False, default=str)
        patterns_json = json.dumps(patterns, indent=2, ensure_ascii=False, default=str)

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                project_name=ctx.project_name,
                client_name=ctx.client_name,
                sector=ctx.sector,
                requirements_summary=ctx.requirements_summary,
                business_drivers=", ".join(ctx.business_drivers or []),
                technical_drivers=", ".join(ctx.technical_drivers or []),
                constraints=", ".join(ctx.constraints or []),
                project_type=sp.project_type,
                complexity_level=sp.complexity_level,
                solution_summary=sp.solution_summary,
                solutions_count=len(solutions),
                solutions_json=solutions_json,
                patterns_count=len(patterns),
                patterns_json=patterns_json,
            )
        except KeyError as exc:
            raise ValueError(
                f"Placeholder missing in user_prompt_template: {exc}"
            ) from exc

        return system_prompt, user_prompt

    def _sanitize_bundle(
        self,
        bundle: dict[str, Any],
        solutions: list[dict[str, Any]],
        patterns: list[dict[str, Any]],
    ) -> dict[str, Any]:
        pattern_map = {p["pattern_id"]: p for p in patterns}
        solution_map = {s["solution_id"]: s for s in solutions}

        recommended_raw = bundle.get("recommended_pattern", {}) if isinstance(bundle, dict) else {}
        if not isinstance(recommended_raw, dict):
            recommended_raw = {}
        rec_pattern_id = str(recommended_raw.get("pattern_id", "")).strip()
        rec_pattern_name = recommended_raw.get("pattern_name", None)
        rec_rationale = str(recommended_raw.get("rationale", "") or "")
        try:
            rec_confidence = float(recommended_raw.get("confidence", 0.0) or 0.0)
        except Exception:
            rec_confidence = 0.0
        rec_confidence = min(1.0, max(0.0, rec_confidence))

        gaps: list[dict[str, str]] = []
        if rec_pattern_id and rec_pattern_id not in pattern_map:
            gaps.append(
                {
                    "question": "No pattern_id valido entre los candidatos",
                    "field": "recommended_pattern.pattern_id",
                    "reason": "El LLM propuso un ID fuera del catalogo recuperado",
                }
            )
            rec_pattern_id = ""
            rec_pattern_name = None
            rec_confidence = 0.0
        elif rec_pattern_id and not rec_pattern_name:
            rec_pattern_name = pattern_map[rec_pattern_id]["pattern_name"]
        elif not rec_pattern_id:
            gaps.append(
                {
                    "question": "No se pudo seleccionar un patron con evidencia suficiente",
                    "field": "recommended_pattern.pattern_id",
                    "reason": "Faltan coincidencias robustas o informacion contextual",
                }
            )

        similar_out = []
        seen_solution_ids = set()
        similar_raw = bundle.get("similar_solutions", []) if isinstance(bundle, dict) else []
        if not isinstance(similar_raw, list):
            similar_raw = []
        for item in similar_raw:
            if not isinstance(item, dict):
                continue
            solution_id = str(item.get("solution_id", "")).strip()
            if not solution_id or solution_id not in solution_map or solution_id in seen_solution_ids:
                continue
            source = solution_map[solution_id]
            similar_out.append(
                {
                    "solution_id": solution_id,
                    "process_id": str(source.get("process_id", "")),
                    "score": float(source.get("score", 0.0)),
                    "summary": str(source.get("summary", "")),
                }
            )
            seen_solution_ids.add(solution_id)

        if not similar_out:
            for source in solutions[:3]:
                similar_out.append(
                    {
                        "solution_id": str(source.get("solution_id", "")),
                        "process_id": str(source.get("process_id", "")),
                        "score": float(source.get("score", 0.0)),
                        "summary": str(source.get("summary", "")),
                    }
                )

        tech_out = []
        tech_raw = bundle.get("technical_recommendations", []) if isinstance(bundle, dict) else []
        if not isinstance(tech_raw, list):
            tech_raw = []
        for item in tech_raw:
            if not isinstance(item, dict):
                continue
            layer = str(item.get("layer", "")).lower()
            priority = str(item.get("priority", "medium")).lower()
            if layer not in VALID_LAYERS:
                continue
            if priority not in VALID_PRIORITIES:
                priority = "medium"
            evidence_refs = item.get("evidence_refs", [])
            if not isinstance(evidence_refs, list):
                evidence_refs = []
            tech_out.append(
                {
                    "layer": layer,
                    "recommendation": str(item.get("recommendation", "")),
                    "priority": priority,
                    "evidence_refs": [str(x) for x in evidence_refs if x is not None],
                }
            )

        llm_gaps_raw = bundle.get("gaps", []) if isinstance(bundle, dict) else []
        if isinstance(llm_gaps_raw, list):
            for gap in llm_gaps_raw:
                if not isinstance(gap, dict):
                    continue
                gaps.append(
                    {
                        "question": str(gap.get("question", "")),
                        "field": str(gap.get("field", "")),
                        "reason": str(gap.get("reason", "")),
                    }
                )

        return {
            "recommended_pattern": {
                "pattern_id": rec_pattern_id,
                "pattern_name": rec_pattern_name,
                "confidence": rec_confidence,
                "rationale": rec_rationale,
            },
            "similar_solutions": similar_out,
            "technical_recommendations": tech_out,
            "gaps": gaps,
        }

    async def execute(self, state: ProjectEstimationState) -> ProjectEstimationState:
        """
        Execute dual recommendation.

        Error handling is non-blocking by design: any failure only appends warning and returns state.
        """
        execution_start = datetime.utcnow()
        input_hash = self._hash_state(state)

        try:
            self.validate_input(state)

            query_text = self._build_recommendation_query(state)
            embedding = await self._generate_embedding(query_text)

            solutions_raw = await self._query_index(
                index_name=self._global_solutions_index,
                vector_field="solution_vector",
                query_text=query_text,
                embedding=embedding,
                top_k=5,
            )
            patterns_raw = await self._query_index(
                index_name=self._patterns_catalog_index,
                vector_field="pattern_vector",
                query_text=query_text,
                embedding=embedding,
                top_k=5,
            )

            solutions = self._map_solution_candidates(solutions_raw)
            patterns = self._map_pattern_candidates(patterns_raw)

            system_prompt, user_prompt = self._build_llm_prompts(state, solutions, patterns)
            raw_response = await self._llm_client.complete(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=0.1,
                metadata={"agent_name": self.name},
            )
            parsed = self._parse_response(raw_response)
            bundle = self._sanitize_bundle(parsed, solutions, patterns)

            self._update_state(state, bundle)
            state.update_timestamp()

            execution_end = datetime.utcnow()
            output_hash = self._hash_state(state)
            state.audit_trail.add_execution(
                AgentExecution(
                    agent_name=self.name,
                    started_at=execution_start,
                    completed_at=execution_end,
                    status="success",
                    input_hash=input_hash,
                    output_hash=output_hash,
                    metadata={
                        "execution_time_ms": (execution_end - execution_start).total_seconds() * 1000,
                        "solutions_candidates": len(solutions),
                        "patterns_candidates": len(patterns),
                    },
                )
            )
            return state

        except Exception as e:
            warning = f"PatternRecommendationAgent skipped due to error: {e}"
            self._append_warning(state, warning)
            state.audit_trail.add_execution(
                AgentExecution(
                    agent_name=self.name,
                    started_at=execution_start,
                    completed_at=datetime.utcnow(),
                    status="failed",
                    input_hash=input_hash,
                    output_hash=input_hash,
                    metadata={"error_type": type(e).__name__, "non_blocking": True},
                    error_message=str(e),
                )
            )
            return state
