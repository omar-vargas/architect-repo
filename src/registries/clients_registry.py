"""Registry for infrastructure clients (LLM, Search)."""

from src.core.base_service_registry import BaseServiceRegistry, register_service
from src.infrastructure.azure_openai_client import AzureOpenAIClient, AzureOpenAISettings
from src.infrastructure.azure_search_service import MultiIndexSearchClient


class ClientsRegistry(BaseServiceRegistry):
    """Registers LLM and Search clients as singletons."""

    @register_service
    def register_llm_client(self) -> None:
        """Register Azure OpenAI client as singleton."""
        def factory() -> AzureOpenAIClient:
            s = self.container.settings
            settings = AzureOpenAISettings(
                api_key=s.azure_openai.api_key,
                endpoint=s.azure_openai.endpoint,
                deployment_name=s.azure_openai.deployment_name,
                api_version=s.azure_openai.api_version,
            )
            return AzureOpenAIClient(settings=settings)
        self.container.add_singleton(AzureOpenAIClient, factory)

    @register_service
    def register_search_client(self) -> None:
        """Register MultiIndexSearchClient as singleton."""
        def factory() -> MultiIndexSearchClient:
            s = self.container.settings
            return MultiIndexSearchClient(
                endpoint=s.azure_search.endpoint,
                api_key=s.azure_search.api_key,
                semantic_config_name=s.azure_search.semantic_config_name,
            )
        self.container.add_singleton(MultiIndexSearchClient, factory)
