"""Azure OpenAI client implementation."""

import json
import logging
from typing import Any, Callable, Optional

from openai import AsyncAzureOpenAI
from openai import APIError, RateLimitError as OpenAIRateLimitError

from src.core.exceptions import LLMConnectionError, LLMRateLimitError, LLMResponseError
from src.core.types import MetadataDict

# Tipo: (tool_name: str, arguments: dict) -> str (resultado para devolver al modelo)
ToolExecutor = Callable[[str, dict[str, Any]], Any]


class AzureOpenAISettings:
    """Settings for Azure OpenAI client."""

    def __init__(
        self,
        api_key: str,
        endpoint: str,
        deployment_name: str = "gpt-4.1-CoA",
        api_version: str = "2024-02-15-preview",
    ):
        self.api_key = api_key
        self.endpoint = endpoint
        self.deployment_name = deployment_name
        self.api_version = api_version


class AzureOpenAIClient:
    """
    Azure OpenAI client implementing LLMInterface.
    
    Wraps AsyncAzureOpenAI with:
    - Error handling and retry logic
    - Structured logging
    - Metadata tracking for observability
    """

    def __init__(
        self,
        settings: AzureOpenAISettings,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize Azure OpenAI client.
        
        Args:
            settings: Azure OpenAI configuration
            logger: Optional logger
        """
        self._settings = settings
        self._logger = logger or logging.getLogger(self.__class__.__name__)
        
        try:
            self._client = AsyncAzureOpenAI(
                api_key=settings.api_key,
                api_version=settings.api_version,
                azure_endpoint=settings.endpoint,
            )
            self._logger.info(f"Initialized Azure OpenAI client with deployment: {settings.deployment_name}")
        except Exception as e:
            self._logger.error(f"Failed to initialize Azure OpenAI client: {e}")
            raise LLMConnectionError(f"Azure OpenAI initialization failed: {e}")

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        metadata: Optional[MetadataDict] = None,
    ) -> str:
        """
        Generate a completion from Azure OpenAI.
        
        Args:
            system_prompt: System-level instructions
            user_prompt: User query or task
            temperature: Sampling temperature (0.0-1.0)
            max_tokens: Maximum tokens in response
            metadata: Optional metadata for logging
            
        Returns:
            Generated text response
            
        Raises:
            LLMConnectionError: If connection fails
            LLMResponseError: If response is invalid
            LLMRateLimitError: If rate limit exceeded
        """
        try:
            self._logger.debug(
                f"Calling Azure OpenAI - System prompt length: {len(system_prompt)}, "
                f"User prompt length: {len(user_prompt)}"
            )

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            response = await self._client.chat.completions.create(
                model=self._settings.deployment_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if not response.choices or len(response.choices) == 0:
                raise LLMResponseError("No choices in response")

            content = response.choices[0].message.content
            if content is None:
                raise LLMResponseError("Response content is None")

            self._logger.debug(f"Received response length: {len(content)}")
            
            # Log token usage if available
            if hasattr(response, 'usage') and response.usage:
                self._logger.info(
                    f"Token usage - Prompt: {response.usage.prompt_tokens}, "
                    f"Completion: {response.usage.completion_tokens}, "
                    f"Total: {response.usage.total_tokens}"
                )

            return content

        except OpenAIRateLimitError as e:
            self._logger.warning(f"Rate limit exceeded: {e}")
            raise LLMRateLimitError(f"Azure OpenAI rate limit exceeded: {e}")

        except APIError as e:
            self._logger.error(f"Azure OpenAI API error: {e}")
            raise LLMConnectionError(f"Azure OpenAI API error: {e}")

        except Exception as e:
            self._logger.error(f"Unexpected error calling Azure OpenAI: {e}")
            raise LLMResponseError(f"Unexpected error: {e}")

    async def complete_with_tools(
        self,
        system_prompt: str,
        user_prompt: str,
        tools: list[dict[str, Any]],
        tool_executor: ToolExecutor,
        *,
        temperature: float = 0.2,
        max_tokens: Optional[int] = None,
        max_rounds: int = 10,
        tool_calls_used: Optional[list[tuple[str, dict[str, Any]]]] = None,
    ) -> str:
        """
        Completion con tool calling: el modelo puede invocar tools; se ejecutan y se
        reenvía el resultado hasta que el modelo responde sin tool_calls.
        tool_executor: async (name, arguments_dict) -> str (o awaitable que devuelve str).
        tool_calls_used: si se pasa una lista, se rellenará con (tool_name, arguments) por cada invocación.
        """
        if tool_calls_used is not None:
            tool_calls_used.clear()
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        tools_param = [{"type": "function", "function": t} for t in tools]
        rounds = 0
        while rounds < max_rounds:
            rounds += 1
            response = await self._client.chat.completions.create(
                model=self._settings.deployment_name,
                messages=messages,
                tools=tools_param,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            choice = response.choices[0] if response.choices else None
            if not choice:
                raise LLMResponseError("No choices in response")
            msg = choice.message
            if getattr(msg, "tool_calls", None) and len(msg.tool_calls) > 0:
                tool_calls_serial = [
                    {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"}}
                    for tc in msg.tool_calls
                ]
                messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": tool_calls_serial})
                for tc in msg.tool_calls:
                    name = tc.function.name
                    args = json.loads(tc.function.arguments) if getattr(tc.function, "arguments", None) else {}
                    self._logger.info("Tool invoked: %s | args=%s", name, args)
                    if tool_calls_used is not None:
                        tool_calls_used.append((name, args))
                    result = tool_executor(name, args)
                    if hasattr(result, "__await__"):
                        result = await result
                    messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": str(result)}
                    )
                continue
            if msg.content is None:
                raise LLMResponseError("Response content is None")
            return msg.content
        raise LLMResponseError(f"Max tool rounds ({max_rounds}) exceeded")

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        metadata: Optional[MetadataDict] = None,
    ) -> dict[str, Any]:
        """
        Generate a JSON-formatted completion.
        
        Args:
            system_prompt: System instructions (should specify JSON format)
            user_prompt: User query or task
            temperature: Sampling temperature
            metadata: Optional metadata for logging
            
        Returns:
            Parsed JSON response as dictionary
            
        Raises:
            LLMConnectionError: If connection fails
            LLMResponseError: If response is invalid or not JSON
            LLMRateLimitError: If rate limit exceeded
        """
        # Enhance system prompt to ensure JSON output
        json_system_prompt = (
            f"{system_prompt}\n\n"
            "IMPORTANT: You must respond with valid JSON only. "
            "Do not include any explanatory text before or after the JSON."
        )

        raw_response = await self.complete(
            system_prompt=json_system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            metadata=metadata,
        )

        try:
            # Try to parse as JSON
            parsed = json.loads(raw_response)
            return parsed
        except json.JSONDecodeError as e:
            # Try to extract JSON from markdown code blocks
            if "```json" in raw_response:
                try:
                    json_start = raw_response.index("```json") + 7
                    json_end = raw_response.index("```", json_start)
                    json_str = raw_response[json_start:json_end].strip()
                    parsed = json.loads(json_str)
                    self._logger.warning("Extracted JSON from markdown code block")
                    return parsed
                except (ValueError, json.JSONDecodeError):
                    pass

            self._logger.error(f"Failed to parse JSON response: {e}")
            raise LLMResponseError(
                f"Response is not valid JSON: {e}", raw_response=raw_response
            )
