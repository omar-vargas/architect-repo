"""Search service interface protocol definition."""

from typing import Any, Protocol

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    """Domain model for a search result."""

    document_id: str = Field(..., description="Unique document identifier")
    title: str = Field("", description="Document title")
    content: str = Field(..., description="Document content/excerpt")
    score: float = Field(..., ge=0, le=1, description="Relevance score (0-1)")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    highlights: list[str] = Field(default_factory=list, description="Highlighted excerpts")

    class Config:
        """Pydantic configuration."""

        frozen = False


class SearchInterface(Protocol):
    """
    Protocol defining the interface for search services.
    
    This abstraction allows swapping search providers (Azure Search, Elasticsearch, etc.)
    without changing agent code.
    """

    async def semantic_search(
        self,
        query: str,
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[SearchResult]:
        """
        Perform semantic search using natural language query.
        
        Args:
            query: Natural language search query
            top_k: Number of results to return
            filters: Optional filters (e.g., {"sector": "healthcare"})
            
        Returns:
            List of search results ordered by relevance
            
        Raises:
            SearchConnectionError: If connection fails
            SearchQueryError: If query execution fails
        """
        ...

    async def hybrid_search(
        self,
        query: str,
        vector: list[float] | None = None,
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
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
        ...

    async def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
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
        ...
