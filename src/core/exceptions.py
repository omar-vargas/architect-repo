"""Domain exceptions for the presales estimation system."""


class EstimationError(Exception):
    """Base exception for all estimation-related errors."""

    pass


class AgentError(EstimationError):
    """Base exception for agent-related errors."""

    pass


class AgentExecutionError(AgentError):
    """Raised when an agent fails to execute successfully."""

    def __init__(self, agent_name: str, message: str, original_error: Exception | None = None):
        self.agent_name = agent_name
        self.original_error = original_error
        super().__init__(f"Agent '{agent_name}' execution failed: {message}")


class AgentValidationError(AgentError):
    """Raised when agent input validation fails."""

    def __init__(self, agent_name: str, validation_message: str):
        self.agent_name = agent_name
        self.validation_message = validation_message
        super().__init__(f"Agent '{agent_name}' validation failed: {validation_message}")


class AgentNotFoundError(AgentError):
    """Raised when requested agent is not found in registry."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        super().__init__(f"Agent '{agent_name}' not found in registry")


class SearchError(EstimationError):
    """Base exception for search service errors."""

    pass


class SearchConnectionError(SearchError):
    """Raised when connection to Azure Search fails."""

    pass


class SearchQueryError(SearchError):
    """Raised when search query execution fails."""

    def __init__(self, query: str, message: str):
        self.query = query
        super().__init__(f"Search query failed: {message}")


class LLMError(EstimationError):
    """Base exception for LLM client errors."""

    pass


class LLMConnectionError(LLMError):
    """Raised when connection to Azure OpenAI fails."""

    pass


class LLMResponseError(LLMError):
    """Raised when LLM response is invalid or cannot be parsed."""

    def __init__(self, message: str, raw_response: str | None = None):
        self.raw_response = raw_response
        super().__init__(f"LLM response error: {message}")


class LLMRateLimitError(LLMError):
    """Raised when LLM rate limit is exceeded."""

    pass


class StateError(EstimationError):
    """Base exception for state-related errors."""

    pass


class StateValidationError(StateError):
    """Raised when state validation fails."""

    def __init__(self, section: str, message: str):
        self.section = section
        super().__init__(f"State validation failed for '{section}': {message}")


class StateIncompleteError(StateError):
    """Raised when required state sections are missing."""

    def __init__(self, missing_sections: list[str]):
        self.missing_sections = missing_sections
        sections_str = ", ".join(missing_sections)
        super().__init__(f"State incomplete. Missing sections: {sections_str}")


class ConfigurationError(EstimationError):
    """Raised when configuration is invalid or missing."""

    pass


class OrchestrationError(EstimationError):
    """Raised when LangGraph orchestration fails."""

    pass
