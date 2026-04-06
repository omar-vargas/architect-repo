"""
Módulo de ingestión de documentos a Azure AI Search.

Este módulo proporciona un pipeline modular y configurable para:
- Extraer texto de documentos (PDF, DOCX, XLSX)
- Clasificar documentos usando LLM
- Generar chunks con overlap
- Generar embeddings
- Indexar en Azure AI Search
"""

from src.ingestion.config.doc_types import DOC_TYPES, DocType
from src.ingestion.config.ingestion_config import IngestionConfig
from src.ingestion.services.ingestion_service import IngestionService

__all__ = [
    "DOC_TYPES",
    "DocType",
    "IngestionConfig",
    "IngestionService",
]
