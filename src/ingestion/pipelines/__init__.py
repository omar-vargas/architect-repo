"""Pipelines de ingestión."""

from src.ingestion.pipelines.base_pipeline import BasePipeline
from src.ingestion.pipelines.document_ingestion_pipeline import DocumentIngestionPipeline

__all__ = ["BasePipeline", "DocumentIngestionPipeline"]
