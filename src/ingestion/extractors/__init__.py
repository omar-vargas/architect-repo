"""Extractores de texto."""

from src.ingestion.extractors.base_extractor import BaseExtractor, ExtractionResult
from src.ingestion.extractors.extractor_factory import ExtractorFactory

__all__ = ["BaseExtractor", "ExtractionResult", "ExtractorFactory"]
