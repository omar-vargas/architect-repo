"""Process Context Agent - builds project_context from input plus RAG evidence (FASE A)."""

from collections import defaultdict
from typing import Any

from src.agents.base_agent import BaseAgent
from src.domain.state.project_context import ProjectContext
from src.domain.state.project_estimation_state import ProjectEstimationState

# Retrieval tuning for FASE A
TOP_K_RESULTS = 80
MAX_PROCESSES = 5
MAX_CHUNKS_PER_PROCESS = 10

# Priority order used when diversifying chunks within a process
DOC_TYPE_PRIORITY = [
    "anexo_tecnico",
    "informe",
    "pliego_condiciones",
    "minuta_contrato",
    "evaluacion",
    "adenda",
    "acta",
    "otro",
]


class ProcessContextAgent(BaseAgent):
    """
    FASE A agent for PoC flow.

    Builds normalized ProjectContext from request input and augments it with
    RAG evidence from Azure Search so FASE B can curate chunks correctly.
    """

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "process_context"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """Validate that we have enough input to create project context."""
        if not hasattr(state, "raw_process_input") or state.raw_process_input is None:
            if not state.estimation_id:
                from src.core.exceptions import AgentValidationError

                raise AgentValidationError(
                    "ProcessContextAgent requires raw_process_input or estimation_id in state"
                )
        return True

    async def _build_prompt(self, state: ProjectEstimationState) -> tuple[str, str]:
        """This agent does not use LLM prompts."""
        return "", ""

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """This agent does not parse LLM responses."""
        return {}

    def _extract_general_info(self, raw_input: dict[str, Any]) -> dict[str, str]:
        """Normalize general_info payload from API request."""
        general_info_raw = raw_input.get("general_info", {})
        if not isinstance(general_info_raw, dict):
            return {}

        def pick(*keys: str) -> str:
            for key in keys:
                value = general_info_raw.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
            return ""

        return {
            "client_name": pick("client_name"),
            "business_area": pick("business_area", "bussines_Area", "businessArea"),
            "strategic_manager": pick("strategic_manager", "StrategicManager"),
            "impacted_area": pick("impacted_area", "Impacted_Area"),
            "project_objective": pick("project_objective", "goal_area"),
            "initiative_type": pick("initiative_type", "Initiative_Type"),
            "need_type": pick("need_type", "Need_Type"),
            "priority": pick("priority", "Priority"),
            "horizon": pick("horizon", "Horizon"),
            "sector": pick("sector"),
        }

    def _build_search_query(self, state: ProjectEstimationState, raw_input: dict[str, Any]) -> str:
        """Build a robust query string from structured request fields."""
        general_info = self._extract_general_info(raw_input)
        general_info_text = " ".join(value for value in general_info.values() if value)
        query_parts = [
            raw_input.get("project_name", ""),
            raw_input.get("requirements_summary", ""),
            raw_input.get("sector", ""),
            " ".join(raw_input.get("business_drivers", [])),
            " ".join(raw_input.get("technical_drivers", [])),
            " ".join(raw_input.get("constraints", [])),
            " ".join(raw_input.get("existing_systems", [])),
            general_info_text,
        ]
        query = " ".join(part.strip() for part in query_parts if isinstance(part, str) and part.strip())
        return query or (state.project_query or state.estimation_id or "proyecto")

    def _score_process(self, scores: list[float]) -> tuple[float, float]:
        """Compute process ranking tuple: max score + top-3 average."""
        if not scores:
            return 0.0, 0.0
        ordered = sorted(scores, reverse=True)
        max_score = ordered[0]
        top3_avg = sum(ordered[:3]) / min(3, len(ordered))
        return max_score, top3_avg

    def _normalize_excluded_ids(self, state: ProjectEstimationState) -> set[str]:
        excluded = set()
        for pid in state.exclude_process_ids:
            if isinstance(pid, str) and pid.strip():
                excluded.add(pid.strip())
        return excluded

    async def _retrieve_rag_context(
        self, search_query: str, excluded_process_ids: set[str]
    ) -> dict[str, Any]:
        """
        Retrieve and diversify search evidence from Azure Search.

        Returns:
            Dict with raw_search_results, processes_analyzed, retrieval_confidence.
        """
        if not self._search_client:
            self._logger.warning("ProcessContextAgent: search client is not configured")
            return {
                "raw_search_results": [],
                "processes_analyzed": [],
                "retrieval_confidence": 0.0,
            }

        index_name = self.primary_index()
        if not index_name:
            self._logger.warning("ProcessContextAgent: no primary index configured for semantic search")
            return {
                "raw_search_results": [],
                "processes_analyzed": [],
                "retrieval_confidence": 0.0,
            }

        try:
            results = await self._search_client.semantic_search(
                index_name=index_name,
                query=search_query,
                top_k=TOP_K_RESULTS,
                filters=None,
            )
        except Exception as e:
            self._logger.warning(f"ProcessContextAgent: search failed, continuing without RAG: {e}")
            return {
                "raw_search_results": [],
                "processes_analyzed": [],
                "retrieval_confidence": 0.0,
            }

        if not results:
            self._logger.info("ProcessContextAgent: no search results")
            return {
                "raw_search_results": [],
                "processes_analyzed": [],
                "retrieval_confidence": 0.0,
            }

        if excluded_process_ids:
            results = [
                r
                for r in results
                if str((r.metadata or {}).get("process_id", "")).strip() not in excluded_process_ids
            ]
            self._logger.info(
                "ProcessContextAgent: applied leakage exclusion for %s process_id(s)",
                len(excluded_process_ids),
            )

        if not results:
            self._logger.info("ProcessContextAgent: no results after exclusion filter")
            return {
                "raw_search_results": [],
                "processes_analyzed": [],
                "retrieval_confidence": 0.0,
            }

        process_groups: dict[str, list[Any]] = defaultdict(list)
        for item in results:
            process_id = str(item.metadata.get("process_id", "unknown"))
            process_groups[process_id].append(item)

        ranked_processes = sorted(
            [(pid, *self._score_process([x.score for x in chunks])) for pid, chunks in process_groups.items()],
            key=lambda x: (x[1], x[2]),
            reverse=True,
        )
        selected_processes = [pid for pid, _, _ in ranked_processes[:MAX_PROCESSES]]

        curated_results: list[dict[str, Any]] = []
        for process_rank, process_id in enumerate(selected_processes, start=1):
            chunks = process_groups.get(process_id, [])
            chunks_by_doc_type: dict[str, list[Any]] = defaultdict(list)
            for chunk in chunks:
                doc_type = str(chunk.metadata.get("doc_type", "otro"))
                chunks_by_doc_type[doc_type].append(chunk)

            for doc_type in chunks_by_doc_type:
                chunks_by_doc_type[doc_type].sort(key=lambda x: x.score, reverse=True)

            selected_chunks: list[Any] = []
            for doc_type in DOC_TYPE_PRIORITY:
                selected_chunks.extend(chunks_by_doc_type.get(doc_type, [])[:2])
                if len(selected_chunks) >= MAX_CHUNKS_PER_PROCESS:
                    break

            if len(selected_chunks) < MAX_CHUNKS_PER_PROCESS:
                leftovers: list[Any] = []
                for doc_type, type_chunks in chunks_by_doc_type.items():
                    if doc_type not in DOC_TYPE_PRIORITY:
                        leftovers.extend(type_chunks)
                leftovers.sort(key=lambda x: x.score, reverse=True)
                selected_chunks.extend(leftovers[: MAX_CHUNKS_PER_PROCESS - len(selected_chunks)])

            for rank_in_process, chunk in enumerate(selected_chunks[:MAX_CHUNKS_PER_PROCESS], start=1):
                metadata = chunk.metadata or {}
                content = chunk.content or ""
                curated_results.append(
                    {
                        "rank": len(curated_results) + 1,
                        "process_id": str(metadata.get("process_id", process_id)),
                        "process_rank": process_rank,
                        "chunk_rank_in_process": rank_in_process,
                        "id": str(chunk.document_id or "unknown"),
                        "doc_id": str(metadata.get("doc_id", "unknown")),
                        "doc_name": str(chunk.title or "unknown"),
                        "title": str(chunk.title or "unknown"),
                        "score": float(chunk.score or 0.0),
                        "doc_type": str(metadata.get("doc_type", "otro")),
                        "chunk_index": int(metadata.get("chunk_index", 0) or 0),
                        "chunk_total": int(metadata.get("chunk_total", 0) or 0),
                        "utility_class": str(metadata.get("utility_class", "unknown")),
                        "content_preview": content[:500] + "..." if len(content) > 500 else content,
                        "content_length": len(content),
                        "full_content": content,
                    }
                )

        retrieval_confidence = (
            sum(item["score"] for item in curated_results) / len(curated_results)
            if curated_results
            else 0.0
        )
        retrieval_confidence = min(1.0, max(0.0, retrieval_confidence))

        self._logger.info(
            "ProcessContextAgent: collected %s chunks from %s processes",
            len(curated_results),
            len(selected_processes),
        )
        return {
            "raw_search_results": curated_results,
            "processes_analyzed": selected_processes,
            "retrieval_confidence": retrieval_confidence,
        }

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """Build ProjectContext from raw input + retrieval metadata."""
        raw_input = getattr(state, "raw_process_input", {}) or {}
        general_info = self._extract_general_info(raw_input)

        if not raw_input and state.estimation_id:
            raw_input = {
                "project_name": "Unknown Project",
                "client_name": "Unknown Client",
                "sector": "general",
            }
            general_info = {}

        project_name = raw_input.get("project_name") or general_info.get("project_objective") or "Unknown Project"
        client_name = raw_input.get("client_name") or general_info.get("client_name") or "Unknown Client"
        sector = raw_input.get("sector") or general_info.get("sector") or "general"
        requirements_summary = (
            raw_input.get("requirements_summary")
            or general_info.get("project_objective")
            or ""
        )

        project_context = ProjectContext(
            project_name=project_name,
            client_name=client_name,
            sector=sector,
            business_drivers=raw_input.get("business_drivers", []) or [],
            technical_drivers=raw_input.get("technical_drivers", []) or [],
            constraints=raw_input.get("constraints", []) or [],
            requirements_summary=requirements_summary,
            existing_systems=raw_input.get("existing_systems", []) or [],
            target_users=raw_input.get("target_users", "Not specified"),
            expected_scale=raw_input.get("expected_scale", "Not specified"),
            business_context=general_info,
            facts=[],
            hypotheses=[],
            open_questions=[],
            raw_search_results=data.get("raw_search_results", []),
            search_query_used=str(data.get("search_query_used", "")),
            retrieval_confidence=float(data.get("retrieval_confidence", 0.0)),
            processes_analyzed=data.get("processes_analyzed", []),
        )

        state.project_context = project_context
        state.confidence_scores.project_context = project_context.retrieval_confidence

        self._logger.info(
            "ProcessContextAgent: created project_context for '%s' with %s RAG chunks from %s processes",
            project_context.project_name,
            len(project_context.raw_search_results),
            len(project_context.processes_analyzed),
        )

        return state

    async def execute(self, state: ProjectEstimationState) -> ProjectEstimationState:
        """Execute FASE A without LLM but with RAG retrieval."""
        from datetime import datetime

        from src.domain.state.audit_trail import AgentExecution

        execution_start = datetime.utcnow()
        input_hash = self._hash_state(state)

        try:
            self._logger.info("Executing %s agent (FASE A - RAG enabled, no LLM)", self.name)

            self.validate_input(state)

            raw_input = getattr(state, "raw_process_input", {}) or {}
            search_query = self._build_search_query(state, raw_input)
            excluded = self._normalize_excluded_ids(state)
            rag_data = await self._retrieve_rag_context(search_query, excluded)
            rag_data["search_query_used"] = search_query

            updated_state = self._update_state(state, rag_data)
            updated_state.update_timestamp()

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
                    "skip_llm": True,
                    "rag_enabled": True,
                    "rag_chunks": len(updated_state.project_context.raw_search_results)
                    if updated_state.project_context
                    else 0,
                    "processes_analyzed": len(updated_state.project_context.processes_analyzed)
                    if updated_state.project_context
                    else 0,
                },
            )
            updated_state.audit_trail.add_execution(execution_record)

            self._logger.info("Agent '%s' completed successfully", self.name)
            return updated_state

        except Exception as e:
            self._logger.error("Agent '%s' execution failed: %s", self.name, str(e))

            from src.core.exceptions import AgentExecutionError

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

            raise AgentExecutionError(agent_name=self.name, message=str(e), original_error=e)
