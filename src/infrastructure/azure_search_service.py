"""Azure Cognitive Search service implementation.

Index schema (epm-documents): id (key), doc_id, process_id, doc_name, doc_type,
chunk_index, chunk_total, chunk_name, chunk_text (searchable), utility_class,
chunk_tokens, chunk_size_target, overlap_target, source_path, chunk_vector (1536).
"""

import logging
from typing import Any, Optional

from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import AzureError
from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizableTextQuery, VectorizedQuery

from src.core.exceptions import SearchConnectionError, SearchQueryError
from src.core.interfaces.search_interface import SearchResult

# Field names for index epm-documents
EPM_INDEX_TEXT_FIELD = "chunk_text"
EPM_INDEX_VECTOR_FIELD = "chunk_vector"


class AzureSearchSettings:
    """Settings for Azure Search service."""

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        index_name: str,
        semantic_config_name: str = "default",
    ):
        self.endpoint = endpoint
        self.api_key = api_key
        self.index_name = index_name
        self.semantic_config_name = semantic_config_name


class AzureSearchService:
    """
    Azure Cognitive Search service implementing SearchInterface.
    
    Provides semantic, hybrid, and keyword search capabilities using Azure AI Search SDK.
    """

    def __init__(
        self,
        settings: AzureSearchSettings,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize Azure Search service.
        
        Args:
            settings: Azure Search configuration
            logger: Optional logger
        """
        self._settings = settings
        self._logger = logger or logging.getLogger(self.__class__.__name__)
        
        try:
            credential = AzureKeyCredential(settings.api_key)
            self._client = SearchClient(
                endpoint=settings.endpoint,
                index_name=settings.index_name,
                credential=credential,
            )
            self._logger.info(
                f"Initialized Azure Search client for index: {settings.index_name}"
            )
        except Exception as e:
            self._logger.error(f"Failed to initialize Azure Search client: {e}")
            raise SearchConnectionError(f"Azure Search initialization failed: {e}")

    async def semantic_search(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """
        Search using the query (keyword search). Index epm-documents has no semantic
        config, so we use keyword search over chunk_text instead of semantic.
        """
        try:
            self._logger.debug(f"Executing search: '{query}' (top_k={top_k})")

            filter_expression = self._build_filter_expression(filters) if filters else None

            # Keyword search only: no semantic_configuration (index may not have it)
            results = await self._client.search(
                search_text=query,
                top=top_k,
                filter=filter_expression,
            )

            search_results = []
            async for result in results:
                search_results.append(self._to_domain_model(result))

            self._logger.info(f"Search returned {len(search_results)} results")
            return search_results

        except AzureError as e:
            self._logger.error(f"Azure Search error: {e}")
            raise SearchConnectionError(f"Azure Search error: {e}")

        except Exception as e:
            self._logger.error(f"Search failed: {e}")
            raise SearchQueryError(query=query, message=str(e))

    async def hybrid_search(
        self,
        query: str,
        vector: Optional[list[float]] = None,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """
        Perform hybrid search combining keyword and vector search.
        
        Args:
            query: Text query for keyword search
            vector: Optional embedding vector for vector search
            top_k: Number of results to return
            filters: Optional filters
            
        Returns:
            List of search results ordered by combined relevance
            
        Raises:
            SearchConnectionError: If connection fails
            SearchQueryError: If query execution fails
        """
        try:
            self._logger.debug(
                f"Executing hybrid search: '{query}' (top_k={top_k}, has_vector={vector is not None})"
            )

            filter_expression = self._build_filter_expression(filters) if filters else None

            # Build vector queries (index epm-documents uses chunk_vector, 1536 dims)
            vector_queries = []
            if vector:
                vector_queries.append(
                    VectorizedQuery(
                        vector=vector,
                        k_nearest_neighbors=top_k,
                        fields=EPM_INDEX_VECTOR_FIELD,
                    )
                )
            else:
                vector_queries.append(
                    VectorizableTextQuery(
                        text=query,
                        k_nearest_neighbors=top_k,
                        fields=EPM_INDEX_VECTOR_FIELD,
                    )
                )

            results = await self._client.search(
                search_text=query,
                vector_queries=vector_queries,
                query_type="semantic",
                semantic_configuration_name=self._settings.semantic_config_name,
                top=top_k,
                filter=filter_expression,
            )

            search_results = []
            async for result in results:
                search_results.append(self._to_domain_model(result))

            self._logger.info(f"Hybrid search returned {len(search_results)} results")
            return search_results

        except AzureError as e:
            self._logger.error(f"Azure Search error: {e}")
            raise SearchConnectionError(f"Azure Search error: {e}")

        except Exception as e:
            self._logger.error(f"Hybrid search failed: {e}")
            raise SearchQueryError(query=query, message=str(e))

    async def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """
        Perform traditional keyword-based search.
        
        Args:
            query: Keyword search query
            top_k: Number of results to return
            filters: Optional filters
            
        Returns:
            List of search results ordered by relevance
            
        Raises:
            SearchConnectionError: If connection fails
            SearchQueryError: If query execution fails
        """
        try:
            self._logger.debug(f"Executing keyword search: '{query}' (top_k={top_k})")

            filter_expression = self._build_filter_expression(filters) if filters else None

            results = await self._client.search(
                search_text=query,
                top=top_k,
                filter=filter_expression,
            )

            search_results = []
            async for result in results:
                search_results.append(self._to_domain_model(result))

            self._logger.info(f"Keyword search returned {len(search_results)} results")
            return search_results

        except AzureError as e:
            self._logger.error(f"Azure Search error: {e}")
            raise SearchConnectionError(f"Azure Search error: {e}")

        except Exception as e:
            self._logger.error(f"Keyword search failed: {e}")
            raise SearchQueryError(query=query, message=str(e))

    async def vector_only_search(
        self,
        vector: list[float],
        top_k: int,
        filter_expression: Optional[str] = None,
        vector_field: str = EPM_INDEX_VECTOR_FIELD,
    ) -> list[SearchResult]:
        """
        Vector KNN search without keyword text (used for FASE B per-process_id retrieval).
        """
        try:
            vector_queries = [
                VectorizedQuery(
                    vector=vector,
                    k_nearest_neighbors=top_k,
                    fields=vector_field,
                )
            ]
            results = await self._client.search(
                search_text=None,
                vector_queries=vector_queries,
                top=top_k,
                filter=filter_expression,
            )
            search_results: list[SearchResult] = []
            async for result in results:
                search_results.append(self._to_domain_model(result))
            self._logger.info(f"Vector-only search returned {len(search_results)} results")
            return search_results
        except AzureError as e:
            self._logger.error(f"Azure Search error: {e}")
            raise SearchConnectionError(f"Azure Search error: {e}")
        except Exception as e:
            self._logger.error(f"Vector-only search failed: {e}")
            raise SearchQueryError(query="<vector>", message=str(e))

    def _to_domain_model(self, azure_result: dict[str, Any]) -> SearchResult:
        """
        Convert Azure Search result to domain SearchResult model.
        Optimizado para epm-documents; acepta otros índices (p. ej. catálogo de patrones)
        propagando campos extra en metadata.
        """
        document_id = str(azure_result.get("id") or "")
        title = (
            azure_result.get("doc_name")
            or azure_result.get("chunk_name")
            or azure_result.get("pattern_name")
            or ""
        )
        if not isinstance(title, str):
            title = str(title or "")
        desc = azure_result.get("description")
        content = (
            azure_result.get("chunk_text")
            or azure_result.get("summary_text")
            or (desc if isinstance(desc, str) else "")
            or ""
        )
        raw_score = azure_result.get("@search.score", 0.0)
        score = float(raw_score) / 100.0 if raw_score > 1 else float(raw_score)
        metadata = {
            "doc_id": azure_result.get("doc_id"),
            "process_id": azure_result.get("process_id"),
            "doc_type": azure_result.get("doc_type"),
            "chunk_index": azure_result.get("chunk_index"),
            "chunk_total": azure_result.get("chunk_total"),
            "utility_class": azure_result.get("utility_class"),
        }
        # Azure returns @search.highlights as dict of field -> list of fragments when using semantic/keyword
        highlights_raw = azure_result.get("@search.highlights") or {}
        if isinstance(highlights_raw, dict):
            highlights = highlights_raw.get(EPM_INDEX_TEXT_FIELD) or []
        elif isinstance(highlights_raw, list):
            highlights = highlights_raw
        else:
            highlights = []
        if not isinstance(highlights, list):
            highlights = []
        metadata_clean = {k: v for k, v in metadata.items() if v is not None}
        reserved_for_top = {
            "id",
            "chunk_text",
            "summary_text",
            "description",
            "doc_name",
            "chunk_name",
            "pattern_name",
        }
        for key, value in azure_result.items():
            if key.startswith("@search"):
                continue
            if key in reserved_for_top:
                continue
            if value is not None:
                metadata_clean.setdefault(key, value)
        return SearchResult(
            document_id=document_id,
            title=title,
            content=content,
            score=min(1.0, max(0.0, score)),
            metadata=metadata_clean,
            highlights=highlights,
        )

    def _build_filter_expression(self, filters: dict[str, Any]) -> str:
        """
        Build OData filter expression from dictionary.
        
        Args:
            filters: Dictionary of field:value filters
            
        Returns:
            OData filter string
        """
        # Simple implementation - can be enhanced for complex filters
        filter_parts = []
        for field, value in filters.items():
            if isinstance(value, str):
                filter_parts.append(f"{field} eq '{value}'")
            elif isinstance(value, (int, float)):
                filter_parts.append(f"{field} eq {value}")
            elif isinstance(value, bool):
                filter_parts.append(f"{field} eq {str(value).lower()}")

        return " and ".join(filter_parts) if filter_parts else ""

    async def close(self) -> None:
        """Close the search client."""
        await self._client.close()


class MultiIndexSearchClient:
    """
    Un solo cliente que puede buscar en cualquier índice.
    En cada llamada pasas el nombre del índice (ej. "epm-documents", "contratos-historicos").
    Los servicios por índice se crean y cachean bajo demanda.
    """

    def __init__(
        self,
        endpoint: str,
        api_key: str,
        semantic_config_name: str = "default",
        logger: Optional[logging.Logger] = None,
    ):
        self._endpoint = endpoint
        self._api_key = api_key
        self._semantic_config_name = semantic_config_name
        self._logger = logger or logging.getLogger(self.__class__.__name__)
        self._cache: dict[str, AzureSearchService] = {}

    def _get_service(self, index_name: str) -> AzureSearchService:
        """Devuelve el AzureSearchService para ese índice (crea y cachea si hace falta)."""
        if index_name not in self._cache:
            settings = AzureSearchSettings(
                endpoint=self._endpoint,
                api_key=self._api_key,
                index_name=index_name,
                semantic_config_name=self._semantic_config_name,
            )
            self._cache[index_name] = AzureSearchService(settings=settings, logger=self._logger)
        return self._cache[index_name]

    async def semantic_search(
        self,
        index_name: str,
        query: str,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        """Busca en el índice indicado. index_name = nombre real en Azure (ej. epm-documents, contratos-historicos)."""
        svc = self._get_service(index_name)
        return await svc.semantic_search(query=query, top_k=top_k, filters=filters)

    async def hybrid_search(
        self,
        index_name: str,
        query: str,
        vector: Optional[list[float]] = None,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        svc = self._get_service(index_name)
        return await svc.hybrid_search(query=query, vector=vector, top_k=top_k, filters=filters)

    async def keyword_search(
        self,
        index_name: str,
        query: str,
        top_k: int = 10,
        filters: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        svc = self._get_service(index_name)
        return await svc.keyword_search(query=query, top_k=top_k, filters=filters)

    async def vector_only_search(
        self,
        index_name: str,
        vector: list[float],
        top_k: int,
        filter_expression: Optional[str] = None,
        vector_field: str = EPM_INDEX_VECTOR_FIELD,
    ) -> list[SearchResult]:
        svc = self._get_service(index_name)
        return await svc.vector_only_search(
            vector=vector,
            top_k=top_k,
            filter_expression=filter_expression,
            vector_field=vector_field,
        )
