"""FASE B: embeddings, SQL histórico y curación de chunks para SolutionClassificationAgent."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Optional

from openai import AsyncAzureOpenAI

from src.agents.solution_classification_catalog import (
    DOC_TYPE_BUDGET,
    DOC_TYPE_PRIORITY,
    UTILITY_PRIORITY,
)
from src.domain.state.curated_context import CuratedContextChunk
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.services.curated_context_selection import (
    convert_raw_results_to_candidates,
    select_balanced_chunks,
)


class FaseBRetrievalHelper:
    """Recolecta candidatos Azure Search + selección balanceada (sin depender de APIs privadas del cliente)."""

    def __init__(
        self,
        logger: logging.Logger,
        search_client: Any,
        openai_client: Optional[AsyncAzureOpenAI],
        embedding_deployment: Optional[str],
        historical_sql_service: Any,
        primary_index_name: Optional[str],
    ) -> None:
        self._logger = logger
        self._search_client = search_client
        self._openai_client = openai_client
        self._embedding_deployment = embedding_deployment
        self._historical_sql_service = historical_sql_service
        self._primary_index_name = primary_index_name

    async def generate_embedding(self, query: str) -> Optional[list[float]]:
        if not self._openai_client or not self._embedding_deployment:
            self._logger.warning("OpenAI client not configured, cannot generate embeddings")
            return None
        try:
            response = await self._openai_client.embeddings.create(
                input=query,
                model=self._embedding_deployment,
            )
            embedding = response.data[0].embedding
            self._logger.info("Generated embedding with %s dimensions", len(embedding))
            return embedding
        except Exception as e:
            self._logger.error("Error generating embedding: %s", e)
            return None

    async def get_historical_sql_context(
        self, state: ProjectEstimationState
    ) -> Optional[Any]:
        if not self._historical_sql_service:
            self._logger.warning(
                "[SQL CONTEXT] Historical SQL service not configured (DB_ENABLED / registry)."
            )
            return None
        try:
            ctx = state.project_context
            if not ctx:
                self._logger.warning("[SQL CONTEXT] No project_context in state")
                return None
            client_name = ctx.client_name or "Unknown"
            project_name = ctx.project_name or "Unknown"
            historical_context = await self._historical_sql_service.get_context(
                client_name=client_name,
                project_name=project_name,
                top_k=3,
                min_similarity_threshold=0.3,
            )
            if historical_context.found:
                self._logger.info(
                    "[SQL CONTEXT] Found %s similar projects",
                    len(historical_context.matched_projects),
                )
            else:
                self._logger.warning("[SQL CONTEXT] No similar projects (threshold/data).")
            return historical_context
        except Exception as e:
            self._logger.error("[SQL CONTEXT] Failed: %s", e, exc_info=True)
            return None

    async def _search_by_process(
        self,
        query_embedding: list[float],
        process_id: str,
        excluded_process_ids: Optional[set[str]] = None,
        top_k: int = 40,
    ) -> list[Any]:
        excluded_process_ids = excluded_process_ids or set()
        if process_id in excluded_process_ids:
            self._logger.info("Skipping excluded process_id in FASE B search: %s", process_id)
            return []
        idx = self._primary_index_name
        if not idx or not self._search_client:
            return []
        filter_expr = f"process_id eq '{process_id}'"
        for excluded in excluded_process_ids:
            filter_expr += f" and process_id ne '{excluded}'"
        try:
            if hasattr(self._search_client, "vector_only_search"):
                return await self._search_client.vector_only_search(
                    index_name=idx,
                    vector=query_embedding,
                    top_k=top_k,
                    filter_expression=filter_expr,
                )
            # Compat: clientes legacy con _client interno
            from azure.search.documents.models import VectorizedQuery

            results_raw = await self._search_client._client.search(
                search_text=None,
                vector_queries=[
                    VectorizedQuery(
                        vector=query_embedding,
                        k_nearest_neighbors=top_k,
                        fields="chunk_vector",
                    )
                ],
                top=top_k,
                filter=filter_expr,
            )
            results = []
            async for result in results_raw:
                results.append(self._search_client._to_domain_model(result))
            return results
        except Exception as e:
            self._logger.error("Search by process failed for %s: %s", process_id, e)
            return []

    async def collect_candidates_by_process(
        self,
        state: ProjectEstimationState,
        candidate_pool_top_k: int = 40,
    ) -> list[dict[str, Any]]:
        ctx = state.project_context
        if ctx is None:
            return []

        processes = ctx.processes_analyzed if ctx.processes_analyzed else []
        excluded = {
            pid.strip()
            for pid in getattr(state, "exclude_process_ids", [])
            if isinstance(pid, str) and pid.strip()
        }

        if not processes and ctx.raw_search_results:
            process_ids_set = set()
            for result in ctx.raw_search_results:
                pid = result.get("process_id")
                if pid:
                    process_ids_set.add(pid)
            processes = list(process_ids_set)[:5]

        if excluded:
            processes = [p for p in processes if p not in excluded]

        if not processes:
            self._logger.warning("No processes_analyzed; falling back to raw_search_results")
            return convert_raw_results_to_candidates(
                ctx.raw_search_results, excluded_process_ids=excluded
            )

        self._logger.info("FASE B: Collecting candidates from %s processes", len(processes))
        search_query = ctx.search_query_used or ctx.requirements_summary or "proyecto"
        query_embedding = await self.generate_embedding(search_query)
        if not query_embedding:
            self._logger.warning("Could not generate embedding; using raw_search_results")
            return convert_raw_results_to_candidates(
                ctx.raw_search_results, excluded_process_ids=excluded
            )

        all_candidates: list[dict[str, Any]] = []
        for process_id in processes:
            self._logger.info("  Searching process: %s", process_id)
            results = await self._search_by_process(
                query_embedding,
                process_id,
                excluded_process_ids=excluded,
                top_k=candidate_pool_top_k,
            )
            for result in results:
                all_candidates.append(
                    {
                        "process_id": result.metadata.get("process_id", "unknown"),
                        "doc_id": result.metadata.get("doc_id", "unknown"),
                        "doc_name": result.metadata.get("doc_name", "unknown"),
                        "doc_type": result.metadata.get("doc_type", "unknown"),
                        "chunk_index": result.metadata.get("chunk_index", 0),
                        "chunk_total": result.metadata.get("chunk_total", 0),
                        "score": result.score or 0.0,
                        "utility_class": result.metadata.get("utility_class", "unknown"),
                        "content": result.content,
                    }
                )

        if excluded:
            all_candidates = [c for c in all_candidates if c.get("process_id") not in excluded]

        self._logger.info("FASE B: Collected %s total candidates", len(all_candidates))
        return all_candidates

    def select_balanced_chunks(
        self,
        candidates: list[dict[str, Any]],
        final_top_k: int = 12,
        min_chunk_distance: int = 8,
    ) -> list[dict[str, Any]]:
        selected = select_balanced_chunks(
            candidates,
            final_top_k=final_top_k,
            min_chunk_distance=min_chunk_distance,
            doc_type_budget=DOC_TYPE_BUDGET,
            doc_type_priority=DOC_TYPE_PRIORITY,
            utility_priority=UTILITY_PRIORITY,
        )
        distribution: defaultdict[str, int] = defaultdict(int)
        for chunk in selected:
            distribution[chunk["doc_type"]] += 1
        self._logger.info("FASE B: Selected %s chunks", len(selected))
        self._logger.info("  Distribution: %s", dict(distribution))
        return selected

    async def build_curated_context(
        self,
        state: ProjectEstimationState,
        *,
        candidate_pool_top_k: int = 40,
        final_top_k: int = 12,
        min_chunk_distance: int = 8,
    ) -> list[dict[str, Any]]:
        candidates = await self.collect_candidates_by_process(
            state, candidate_pool_top_k=candidate_pool_top_k
        )
        excluded = {
            pid.strip()
            for pid in getattr(state, "exclude_process_ids", [])
            if isinstance(pid, str) and pid.strip()
        }
        if excluded:
            candidates = [c for c in candidates if c.get("process_id") not in excluded]

        curated_chunks = self.select_balanced_chunks(
            candidates,
            final_top_k=final_top_k,
            min_chunk_distance=min_chunk_distance,
        )
        if excluded:
            curated_chunks = [
                c for c in curated_chunks if c.get("process_id") not in excluded
            ]
        state.curated_context = [
            CuratedContextChunk.from_fase_b_dict(c) for c in curated_chunks
        ]
        return curated_chunks
