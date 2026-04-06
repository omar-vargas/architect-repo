"""Project Context Agent - retrieves and normalizes project information using RAG with diversity."""

import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

from azure.search.documents.models import VectorizedQuery
from openai import AsyncAzureOpenAI

from src.agents.base_agent import BaseAgent

# doc_type priority for informativeness
DOC_TYPE_PRIORITY = [
    "propuesta",
    "anexo_tecnico", 
    "estudios_previos",
    "pliego_condiciones",
    "evaluacion",
    "adenda",
]

from src.core.exceptions import AgentValidationError
from src.domain.state.project_context import ProjectContext, Fact, Hypothesis, OpenQuestion, Evidence
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.shared.utils import extract_json_from_text


class ProjectContextAgent(BaseAgent):
    """
    Agent responsible for retrieving and normalizing project context using RAG.
    
    This is the first agent in the workflow. It:
    - Uses the project_query to search for similar projects
    - Generates embeddings for semantic vector search
    - Retrieves relevant documents from Azure Search using RAG
    - Extracts and structures project context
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
        """
        Initialize ProjectContextAgent with RAG capabilities.
        
        Args:
            llm_client: Cliente LLM (para futuro procesamiento)
            search_client: Cliente de búsqueda con semantic_search
            index_names: Lista de índices disponibles
            index_by_alias: Mapeo de alias a nombres de índice
            logger: Logger opcional
            openai_settings: Configuración de Azure OpenAI para embeddings
        """
        super().__init__(llm_client, search_client, index_names, index_by_alias, logger)
        
        # Configurar cliente OpenAI para embeddings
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

    async def _generate_embedding(self, query: str) -> Optional[list[float]]:
        """
        Genera embedding para la query usando Azure OpenAI.
        
        Args:
            query: Texto para generar embedding
            
        Returns:
            Vector de embeddings o None si no está configurado
        """
        if not self._openai_client or not self._embedding_deployment:
            self._logger.warning("OpenAI client not configured, skipping embedding generation")
            return None
        
        try:
            self._logger.info(f"Generating embedding for query (length: {len(query)} chars)")
            
            response = await self._openai_client.embeddings.create(
                input=query,
                model=self._embedding_deployment,
            )
            
            embedding = response.data[0].embedding
            self._logger.info(f"Embedding generated successfully: {len(embedding)} dimensions")
            
            return embedding
        
        except Exception as e:
            self._logger.error(f"Error generating embedding: {e}")
            return None

    async def _search_with_rag(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[dict[str, Any]] = None,
    ) -> list:
        """
        Realiza búsqueda RAG usando embeddings vectoriales.
        
        Args:
            query: Query de búsqueda
            top_k: Número de resultados
            filters: Filtros opcionales
            
        Returns:
            Lista de resultados de búsqueda
        """
        # 1. Generar embedding
        embedding = await self._generate_embedding(query)
        
        if embedding is None:
            # Fallback a búsqueda tradicional si no hay embeddings
            self._logger.warning("Falling back to traditional search (no embeddings)")
            return await self._search_client.semantic_search(
                query=query,
                top_k=top_k,
                filters=filters,
            )
        
        # 2. Búsqueda vectorial pura usando el cliente directo
        self._logger.info(f"Performing RAG vector search (top_k={top_k})")
        
        try:
            from azure.search.documents.models import VectorizedQuery
            
            # Crear query vectorial
            vector_query = VectorizedQuery(
                vector=embedding,
                k_nearest_neighbors=top_k,
                fields="chunk_vector",  # Campo vectorial en el índice
            )
            
            # Construir filtro
            filter_expr = None
            if filters:
                filter_expr = self._search_client._build_filter_expression(filters)
            
            # Búsqueda vectorial pura (sin search_text)
            results_raw = await self._search_client._client.search(
                search_text=None,  # Solo vectorial, sin keywords
                vector_queries=[vector_query],
                top=top_k,
                filter=filter_expr,
            )
            
            # Convertir a modelos de dominio
            results = []
            async for result in results_raw:
                results.append(self._search_client._to_domain_model(result))
            
            self._logger.info(f"RAG search returned {len(results)} results")
            return results
        
        except Exception as e:
            self._logger.error(f"RAG search failed: {e}, falling back to semantic search")
            # Fallback a búsqueda tradicional
            return await self._search_client.semantic_search(
                query=query,
                top_k=top_k,
                filters=filters,
            )

    @property
    def name(self) -> str:
        """Agent name identifier."""
        return "project_context"

    def validate_input(self, state: ProjectEstimationState) -> bool:
        """
        Validate input state. ProjectContextAgent is the first agent,
        so it only needs the estimation_id to be set (or will generate one).
        
        Args:
            state: Current state
            
        Returns:
            True if valid
        """
        # ProjectContextAgent is the entry point - minimal validation
        return True

    @staticmethod
    def _prompt_file_path() -> Path:
        """Return prompt JSON path for this agent."""
        return Path(__file__).resolve().parent.parent / "prompts_agent" / "ProjectContextAgent.json"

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
        """
        Build prompts to extract project context using RAG with diversity strategy.
        
        Strategy:
        1. Retrieve top 100 results without filters
        2. Group by process_id
        3. Select top 5 most relevant processes
        4. Diversify chunks within each process
        5. Structure as facts, hypotheses, and open_questions
        """
        # Query: use user's project_query
        search_query = (state.project_query or state.estimation_id or "presales estimation").strip()
        if not search_query:
            search_query = "presales estimation"
        
        self._logger.info(f"Using RAG query: '{search_query}'")
        
        search_results = []
        raw_results = []
        processes_analyzed = []
        
        if self._search_client:
            try:
                # 1. Retrieve top 100 without doc_type filter
                self._logger.info("Retrieving top 100 results without filters")
                results = await self._search_with_rag(
                    query=search_query,
                    top_k=100,
                    filters=None,  # No filters
                )
                
                self._logger.info(f"Retrieved {len(results)} total results")
                
                # 2. Group by process_id and calculate aggregated scores
                process_groups = defaultdict(list)
                for r in results:
                    process_id = r.metadata.get("process_id", "unknown")
                    process_groups[process_id].append(r)
                
                self._logger.info(f"Found {len(process_groups)} unique processes")
                
                # 3. Calculate aggregated score per process
                process_scores = {}
                for process_id, chunks in process_groups.items():
                    scores = sorted([c.score for c in chunks], reverse=True)
                    # Max score + avg of top 3 as tiebreaker
                    max_score = scores[0] if scores else 0.0
                    top3_avg = sum(scores[:3]) / min(3, len(scores)) if scores else 0.0
                    process_scores[process_id] = (max_score, top3_avg, process_id)
                
                # 4. Select top 5 processes
                top_processes = sorted(
                    process_scores.values(), 
                    key=lambda x: (x[0], x[1]),  # Sort by max_score, then top3_avg
                    reverse=True
                )[:5]
                
                selected_process_ids = [p[2] for p in top_processes]
                processes_analyzed = selected_process_ids
                
                self._logger.info(f"Selected top 5 processes: {selected_process_ids}")
                
                # 5. Diversify chunks within each selected process
                for i, process_id in enumerate(selected_process_ids, 1):
                    chunks = process_groups[process_id]
                    
                    # Group by doc_type within process
                    doc_type_groups = defaultdict(list)
                    for chunk in chunks:
                        doc_type = chunk.metadata.get("doc_type", "unknown")
                        doc_type_groups[doc_type].append(chunk)
                    
                    # Prioritize informative doc_types
                    selected_chunks = []
                    
                    # First, get chunks from priority doc_types (max 3 per type)
                    for doc_type in DOC_TYPE_PRIORITY:
                        if doc_type in doc_type_groups:
                            type_chunks = sorted(
                                doc_type_groups[doc_type],
                                key=lambda x: x.score,
                                reverse=True
                            )[:3]
                            selected_chunks.extend(type_chunks)
                            if len(selected_chunks) >= 10:
                                break
                    
                    # Fill remaining slots with other doc_types if needed
                    if len(selected_chunks) < 10:
                        remaining = []
                        for doc_type, type_chunks in doc_type_groups.items():
                            if doc_type not in DOC_TYPE_PRIORITY:
                                remaining.extend(type_chunks)
                        
                        remaining = sorted(remaining, key=lambda x: x.score, reverse=True)
                        needed = 10 - len(selected_chunks)
                        selected_chunks.extend(remaining[:needed])
                    
                    # Limit to 10 chunks per process
                    selected_chunks = selected_chunks[:10]
                    
                    self._logger.info(
                        f"Process {i}/{len(selected_process_ids)} ({process_id}): "
                        f"selected {len(selected_chunks)} chunks"
                    )
                    
                    # Add to search results
                    for rank_in_process, chunk in enumerate(selected_chunks, 1):
                        search_result = {
                            "process_id": process_id,
                            "process_rank": i,
                            "chunk_rank_in_process": rank_in_process,
                            "title": chunk.title,
                            "content": chunk.content,
                            "score": chunk.score,
                            "metadata": chunk.metadata,
                        }
                        search_results.append(search_result)
                        
                        # Raw results for debug
                        raw_results.append({
                            "rank": len(raw_results) + 1,
                            "process_id": process_id,
                            "process_rank": i,
                            "chunk_rank_in_process": rank_in_process,
                            "id": chunk.metadata.get("id", "unknown"),
                            "doc_id": chunk.metadata.get("doc_id", "unknown"),
                            "title": chunk.title,
                            "score": chunk.score,
                            "doc_type": chunk.metadata.get("doc_type", "unknown"),
                            "chunk_index": chunk.metadata.get("chunk_index", 0),
                            "chunk_total": chunk.metadata.get("chunk_total", 0),
                            "utility_class": chunk.metadata.get("utility_class", "unknown"),
                            "content_preview": chunk.content[:500] + "..." if len(chunk.content) > 500 else chunk.content,
                            "content_length": len(chunk.content),
                            "full_content": chunk.content,
                        })
                
                self._logger.info(f"Final selection: {len(search_results)} chunks from {len(selected_process_ids)} processes")
                
                # Save to state temporarily
                state._temp_search_results = raw_results
                state._temp_search_query = search_query
                state._temp_processes_analyzed = processes_analyzed
                
            except Exception as e:
                self._logger.warning(f"RAG search failed, proceeding without results: {e}")
                state._temp_search_results = []
                state._temp_search_query = search_query
                state._temp_processes_analyzed = []

        prompt_config = self._load_prompt_config()
        system_prompt = prompt_config["system_prompt"]

        search_results_json = json.dumps(search_results, indent=2, ensure_ascii=False)
        processes_analyzed_csv = ", ".join(processes_analyzed) if processes_analyzed else "N/A"

        try:
            user_prompt = prompt_config["user_prompt_template"].format(
                chunks_count=len(search_results),
                processes_count=len(processes_analyzed),
                search_results_json=search_results_json,
                estimation_id=state.estimation_id or "EST-NEW",
                original_query=search_query,
                processes_analyzed_csv=processes_analyzed_csv,
            )
        except KeyError as exc:
            raise ValueError(
                f"Placeholder missing in user_prompt_template: {exc}"
            ) from exc

        return system_prompt, user_prompt

    def _parse_response(self, raw_response: str) -> dict[str, Any]:
        """Parse LLM response into structured data."""
        parsed = extract_json_from_text(raw_response)
        if parsed is None:
            raise ValueError(f"Could not parse JSON from response: {raw_response[:200]}")
        
        return parsed

    def _update_state(
        self, state: ProjectEstimationState, data: dict[str, Any]
    ) -> ProjectEstimationState:
        """Update state with project context including facts, hypotheses, and open_questions."""
        
        # Recuperar resultados de búsqueda guardados temporalmente
        raw_search_results = getattr(state, "_temp_search_results", [])
        search_query_used = getattr(state, "_temp_search_query", "")
        processes_analyzed = getattr(state, "_temp_processes_analyzed", [])
        
        # Parse facts with evidence
        facts = []
        for fact_data in data.get("facts", []):
            try:
                evidence_data = fact_data.get("evidence", {})
                facts.append(Fact(
                    statement=fact_data.get("statement", ""),
                    evidence=Evidence(
                        process_id=str(evidence_data.get("process_id", "unknown")),
                        chunk_id=str(evidence_data.get("chunk_id", "unknown")),
                        doc_name=str(evidence_data.get("doc_name", "unknown")),
                        doc_type=str(evidence_data.get("doc_type", "unknown")),
                    ),
                    category=fact_data.get("category", "other"),
                ))
            except Exception as e:
                self._logger.warning(f"Error parsing fact: {e}")
        
        # Parse hypotheses
        hypotheses = []
        for hyp_data in data.get("hypotheses", []):
            try:
                hypotheses.append(Hypothesis(
                    statement=hyp_data.get("statement", ""),
                    reasoning=hyp_data.get("reasoning", ""),
                    confidence=hyp_data.get("confidence", 0.5),
                ))
            except Exception as e:
                self._logger.warning(f"Error parsing hypothesis: {e}")
        
        # Parse open questions
        open_questions = []
        for q_data in data.get("open_questions", []):
            try:
                open_questions.append(OpenQuestion(
                    question=q_data.get("question", ""),
                    impact=q_data.get("impact", ""),
                    priority=q_data.get("priority", "medium"),
                ))
            except Exception as e:
                self._logger.warning(f"Error parsing open question: {e}")
        
        # Create ProjectContext from parsed data
        project_context = ProjectContext(
            # Core identification
            project_name=data.get("project_name", "Unnamed Project"),
            client_name=data.get("client_name", "Unnamed Client"),
            sector=data.get("sector", "general"),
            
            # New structured fields
            facts=facts,
            hypotheses=hypotheses,
            open_questions=open_questions,
            
            # Legacy fields for backward compatibility
            business_drivers=data.get("business_drivers", []),
            technical_drivers=data.get("technical_drivers", []),
            constraints=data.get("constraints", []),
            requirements_summary=data.get("requirements_summary", ""),
            existing_systems=data.get("existing_systems", []),
            target_users=data.get("target_users", "Not specified"),
            expected_scale=data.get("expected_scale", "Not specified"),
            
            # Metadata and debug
            retrieval_confidence=data.get("retrieval_confidence", 0.5),
            raw_search_results=raw_search_results,
            search_query_used=search_query_used,
            processes_analyzed=processes_analyzed,
        )

        # Update state
        state.project_context = project_context
        state.confidence_scores.project_context = project_context.retrieval_confidence
        
        # Log summary
        self._logger.info(
            f"Extracted context: {len(facts)} facts, {len(hypotheses)} hypotheses, "
            f"{len(open_questions)} open questions from {len(processes_analyzed)} processes"
        )
        
        # Limpiar temporales
        if hasattr(state, "_temp_search_results"):
            delattr(state, "_temp_search_results")
        if hasattr(state, "_temp_search_query"):
            delattr(state, "_temp_search_query")
        if hasattr(state, "_temp_processes_analyzed"):
            delattr(state, "_temp_processes_analyzed")
        
        return state
