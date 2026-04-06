"""LLM client interface protocol definition."""

from typing import Protocol

from src.core.types import MetadataDict


class LLMInterface(Protocol):
    """
    Protocol defining the interface for LLM clients.
    
    This abstraction allows swapping LLM providers without changing agent code.
    """

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int | None = None,
        metadata: MetadataDict | None = None,
    ) -> str:
        """
        Generate a completion from the LLM.
        
        Args:
            system_prompt: System-level instructions for the LLM
            user_prompt: User query or task description
            temperature: Sampling temperature (0.0 = deterministic, 1.0 = creative)
            max_tokens: Maximum tokens in response (None = model default)
            metadata: Optional metadata for tracing/logging
            
        Returns:
            Generated text response
            
        Raises:
            LLMConnectionError: If connection fails
            LLMResponseError: If response is invalid
            LLMRateLimitError: If rate limit exceeded
        """
        ...

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: MetadataDict | None = None,
    ) -> dict[str, any]:
        """
        Generate a JSON-formatted completion from the LLM.
        
        Args:
            system_prompt: System-level instructions (should specify JSON format)
            user_prompt: User query or task description
            temperature: Sampling temperature
            metadata: Optional metadata for tracing/logging
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            LLMConnectionError: If connection fails
            LLMResponseError: If response is invalid or not JSON
            LLMRateLimitError: If rate limit exceeded
        """
        ...
