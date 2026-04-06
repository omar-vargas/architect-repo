"""Configuration settings using Pydantic Settings."""

import json
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI configuration settings."""

    api_key: str = Field(..., description="Azure OpenAI API key")
    endpoint: str = Field(..., description="Azure OpenAI endpoint URL")
    deployment_name: str = Field(
        default="gpt-4.1-CoA", description="Azure OpenAI deployment/model name"
    )
    api_version: str = Field(
        default="2024-02-15-preview", description="Azure OpenAI API version"
    )
    # Embeddings configuration
    embedding_deployment_name: str = Field(
        default="text-embedding-ada-002", 
        description="Azure OpenAI embeddings deployment name"
    )
    embedding_api_version: str = Field(
        default="2023-05-15",
        description="Azure OpenAI API version for embeddings"
    )

    model_config = SettingsConfigDict(
        env_prefix="AZURE_OPENAI_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


class AzureSearchSettings(BaseSettings):
    """Azure Cognitive Search configuration settings."""

    endpoint: str = Field(..., description="Azure Search endpoint URL")
    api_key: str = Field(..., description="Azure Search API key")
    index_name: str = Field(..., description="Azure Search default index name")
    index_name_contratos_historicos: Optional[str] = Field(
        None,
        description="Index for project context / contratos históricos (ProjectContextAgent). If set, that agent uses this index.",
    )
    # Índices adicionales: JSON con clave lógica -> nombre del índice en Azure. Ej: {"contratos_historicos":"contratos-historicos","pliegos":"epm-documents"}
    extra_indices: dict[str, str] = Field(
        default_factory=dict,
        description="Named indices: logical key -> Azure index name (from AZURE_SEARCH_EXTRA_INDICES JSON)",
    )
    # Mapeo agente -> lista de índices (claves lógicas). Un agente puede tener 1 o más índices.
    # Ej: {"project_context": ["contratos_historicos", "pliegos"], "functional_scope": ["pliegos"]}
    agent_search_indices: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Agent name -> list of index keys (AZURE_SEARCH_AGENT_INDICES JSON). Agents not listed use default index once.",
        validation_alias="agent_indices",
    )
    # Alias por agente: alias -> clave de índice. Permite usar index_by_alias('contratos') en el agente.
    # Ej: {"project_context": {"contratos": "contratos_historicos", "pliegos": "pliegos"}}
    agent_index_aliases: dict[str, dict[str, str]] = Field(
        default_factory=dict,
        description="Agent name -> {alias: index_key} (AZURE_SEARCH_AGENT_INDEX_ALIASES JSON). Optional.",
        validation_alias="agent_index_aliases",
    )
    semantic_config_name: str = Field(
        default="default", description="Semantic configuration name"
    )

    model_config = SettingsConfigDict(
        env_prefix="AZURE_SEARCH_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("extra_indices", mode="before")
    @classmethod
    def parse_extra_indices(cls, v: object) -> dict[str, str]:
        if isinstance(v, str):
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                return {}
        if isinstance(v, dict):
            return v
        return {}

    @field_validator("agent_search_indices", mode="before")
    @classmethod
    def parse_agent_search_indices(cls, v: object) -> dict[str, list[str]]:
        if isinstance(v, str):
            try:
                raw = json.loads(v)
            except json.JSONDecodeError:
                return {}
            if isinstance(raw, dict):
                return cls._normalize_agent_indices(raw)
            return {}
        if isinstance(v, dict):
            return cls._normalize_agent_indices(v)
        return {}

    @field_validator("agent_index_aliases", mode="before")
    @classmethod
    def parse_agent_index_aliases(cls, v: object) -> dict[str, dict[str, str]]:
        if isinstance(v, str):
            try:
                raw = json.loads(v)
            except json.JSONDecodeError:
                return {}
            return raw if isinstance(raw, dict) else {}
        if isinstance(v, dict):
            return v
        return {}

    @classmethod
    def _normalize_agent_indices(cls, d: dict) -> dict[str, list[str]]:
        """Convierte valores string -> [s], list -> list, para que sea siempre dict[str, list[str]]."""
        out: dict[str, list[str]] = {}
        for k, val in d.items():
            if isinstance(val, list):
                out[k] = [str(x) for x in val if x]
            elif isinstance(val, str) and val:
                out[k] = [val]
            else:
                out[k] = []
        return out


class SQLSettings(BaseSettings):
    """Azure SQL Server configuration settings."""
    
    server: str = Field(default="", description="SQL Server hostname")
    name: str = Field(default="", description="Database name (DB_NAME)")
    user: str = Field(default="", description="SQL username")
    password: str = Field(default="", description="SQL password")
    driver: str = Field(
        default="ODBC Driver 18 for SQL Server",
        description="ODBC driver"
    )
    port: int = Field(default=1433, description="SQL Server port")
    timeout: int = Field(default=30, description="Connection timeout in seconds")
    enabled: bool = Field(
        default=False,
        description="Enable historical SQL context service"
    )
    
    model_config = SettingsConfigDict(
        env_prefix="DB_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


class AppSettings(BaseSettings):
    """Application-level configuration settings."""

    log_level: str = Field(default="INFO", description="Logging level")
    max_retries: int = Field(default=2, ge=0, le=10, description="Max retry attempts")
    enable_tracing: bool = Field(default=False, description="Enable distributed tracing")
    enable_dual_recommendation: bool = Field(
        default=False,
        description="Enable dual recommendation agent (global solutions + patterns catalog)",
    )
    log_file_path: Optional[str] = Field(None, description="Path to log file")
    # CloudArchitectureAgent: región para Azure Retail Prices API
    azure_pricing_region: str = Field(default="eastus", description="Region for Azure Retail Prices API (e.g. eastus)")
    # URL de documentación Learn para contexto de uso de tecnologías (opcional)
    azure_learn_docs_url: Optional[str] = Field(None, description="MS Learn doc URL for architecture/pricing context")

    model_config = SettingsConfigDict(
        env_prefix="",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


class Settings(BaseSettings):
    """Root settings aggregating all configuration sections."""

    azure_openai: AzureOpenAISettings = Field(default_factory=AzureOpenAISettings)
    azure_search: AzureSearchSettings = Field(default_factory=AzureSearchSettings)
    app: AppSettings = Field(default_factory=AppSettings)
    sql: SQLSettings = Field(default_factory=SQLSettings)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @classmethod
    def load(cls, env_file: str = ".env") -> "Settings":
        """
        Load settings from environment and .env file.
        
        Args:
            env_file: Path to .env file
            
        Returns:
            Settings instance
        """
        return cls(
            azure_openai=AzureOpenAISettings(_env_file=env_file),
            azure_search=AzureSearchSettings(_env_file=env_file),
            app=AppSettings(_env_file=env_file),
            sql=SQLSettings(_env_file=env_file),
        )


# Convenience function to load settings
def load_settings(env_file: str = ".env") -> Settings:
    """
    Load application settings from environment.
    
    Args:
        env_file: Path to .env file (default: ".env")
        
    Returns:
        Settings instance
        
    Raises:
        ValidationError: If required settings are missing or invalid
    """
    return Settings.load(env_file=env_file)
