"""
Configuración del pipeline de ingestión usando Pydantic.

Define todos los parámetros configurables para el proceso de ingestión
de documentos a Azure AI Search.
"""

from pathlib import Path
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class IngestionConfig(BaseModel):
    """Configuración completa del pipeline de ingestión."""
    
    # === AZURE SEARCH ===
    search_endpoint: str = Field(
        ...,
        description="Endpoint de Azure AI Search (ej: https://search-xxx.search.windows.net)"
    )
    search_api_key: str = Field(..., description="API Key de Azure Search")
    search_index_name: str = Field(
        default="coa-propuestas-dev",
        description="Nombre del índice de destino"
    )
    
    # === RUTAS Y ARCHIVOS ===
    source_path: Path = Field(
        ...,
        description="Ruta base de documentos a indexar (absoluta o relativa al proyecto)"
    )
    supported_extensions: List[str] = Field(
        default=[".pdf", ".docx", ".xlsx", ".doc", ".xls"],
        description="Extensiones de archivo a procesar"
    )
    
    # === LÍMITES DE PROCESAMIENTO ===
    max_files: Optional[int] = Field(
        default=None,
        description="Máximo de archivos a procesar (None = sin límite)"
    )
    skip_files: int = Field(
        default=0,
        description="Número de archivos a saltar al inicio (para reanudar)"
    )
    
    # === CHUNKING ===
    chunk_size_words: int = Field(
        default=1000,
        description="Tamaño de chunk en palabras",
        ge=100,
        le=5000
    )
    chunk_overlap_words: int = Field(
        default=100,
        description="Overlap entre chunks en palabras",
        ge=0,
        le=500
    )
    max_chunks_per_file: Optional[int] = Field(
        default=None,
        description="Máximo de chunks por archivo (None = sin límite, todos los chunks)"
    )
    
    # === EXTRACCIÓN ===
    pdf_max_pages: int = Field(
        default=50,
        description="Máximo de páginas a extraer de PDFs (para preview)",
        ge=1
    )
    docx_max_paragraphs: int = Field(
        default=500,
        description="Máximo de párrafos a extraer de Word",
        ge=1
    )
    xlsx_max_sheets: int = Field(
        default=5,
        description="Máximo de hojas a procesar en Excel",
        ge=1
    )
    xlsx_max_rows_per_sheet: int = Field(
        default=200,
        description="Máximo de filas por hoja en Excel",
        ge=1
    )
    
    # === INDEXACIÓN ===
    batch_size: int = Field(
        default=50,
        description="Tamaño de lote para upload a Azure Search",
        ge=1,
        le=1000
    )
    
    # === OPCIONES ===
    dry_run: bool = Field(
        default=False,
        description="Si es True, solo lista archivos sin procesar/indexar"
    )
    verbose: bool = Field(
        default=True,
        description="Imprimir mensajes detallados durante el procesamiento"
    )
    
    # === AZURE OPENAI (para LLM y embeddings) ===
    openai_api_key: str = Field(..., description="Azure OpenAI API Key")
    openai_endpoint: str = Field(..., description="Azure OpenAI Endpoint")
    openai_api_version: str = Field(
        default="2024-02-15-preview",
        description="API Version de Azure OpenAI"
    )
    openai_llm_deployment: str = Field(
        default="gpt-4.1-CoA",
        description="Deployment name para clasificación LLM"
    )
    openai_embedding_deployment: str = Field(
        default="text-embedding-ada-002",
        description="Deployment name para embeddings"
    )
    
    @field_validator("source_path", mode="before")
    @classmethod
    def validate_source_path(cls, v):
        """Convierte string a Path y valida que exista."""
        if isinstance(v, str):
            v = Path(v)
        
        if not v.exists():
            raise ValueError(f"La ruta {v} no existe")
        
        if not v.is_dir():
            raise ValueError(f"La ruta {v} no es un directorio")
        
        return v
    
    @field_validator("chunk_overlap_words")
    @classmethod
    def validate_overlap(cls, v, info):
        """Valida que el overlap sea menor que el chunk_size."""
        chunk_size = info.data.get("chunk_size_words", 1000)
        if v >= chunk_size:
            raise ValueError(
                f"chunk_overlap_words ({v}) debe ser menor que chunk_size_words ({chunk_size})"
            )
        return v
    
    @field_validator("supported_extensions")
    @classmethod
    def normalize_extensions(cls, v):
        """Normaliza extensiones a minúsculas con punto."""
        normalized = []
        for ext in v:
            ext = ext.lower()
            if not ext.startswith("."):
                ext = f".{ext}"
            normalized.append(ext)
        return normalized
    
    model_config = {
        "str_strip_whitespace": True,
        "validate_assignment": True,
    }


def create_config_from_env() -> IngestionConfig:
    """
    Crea configuración desde variables de entorno.
    
    Usa el formato INGESTION_* para las variables.
    
    Example:
        INGESTION_SEARCH_ENDPOINT=https://...
        INGESTION_SEARCH_API_KEY=xxx
        INGESTION_SOURCE_PATH=EstimacionPpta
    """
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    return IngestionConfig(
        # Azure Search
        search_endpoint=os.getenv("INGESTION_SEARCH_ENDPOINT"),
        search_api_key=os.getenv("INGESTION_SEARCH_API_KEY"),
        search_index_name=os.getenv("INGESTION_SEARCH_INDEX_NAME", "coa-propuestas-dev"),
        
        # Source
        source_path=os.getenv("INGESTION_SOURCE_PATH", "EstimacionPpta"),
        
        # Processing
        max_files=int(os.getenv("INGESTION_MAX_FILES")) if os.getenv("INGESTION_MAX_FILES") else None,
        skip_files=int(os.getenv("INGESTION_SKIP_FILES", "0")),
        chunk_size_words=int(os.getenv("INGESTION_CHUNK_SIZE_WORDS", "1000")),
        chunk_overlap_words=int(os.getenv("INGESTION_CHUNK_OVERLAP_WORDS", "100")),
        max_chunks_per_file=int(os.getenv("INGESTION_MAX_CHUNKS_PER_FILE")) if os.getenv("INGESTION_MAX_CHUNKS_PER_FILE") else None,
        batch_size=int(os.getenv("INGESTION_BATCH_SIZE", "50")),
        
        # Azure OpenAI (reusa las existentes)
        openai_api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        openai_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
        openai_llm_deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME", "gpt-4.1-CoA"),
        openai_embedding_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME", "text-embedding-ada-002"),
    )
