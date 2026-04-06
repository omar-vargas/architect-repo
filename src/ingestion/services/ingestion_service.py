"""
Servicio de alto nivel para ingestión de documentos.

Proporciona una interfaz simple para ejecutar el pipeline de ingestión.
"""

from pathlib import Path
from typing import Optional

from src.ingestion.config.ingestion_config import IngestionConfig, create_config_from_env
from src.ingestion.pipelines.document_ingestion_pipeline import DocumentIngestionPipeline
from src.ingestion.pipelines.base_pipeline import PipelineResult


class IngestionService:
    """
    Servicio de ingestión de documentos.
    
    Proporciona métodos convenientes para ejecutar pipelines de ingestión
    con configuración desde variables de entorno o parametrizada.
    """
    
    @staticmethod
    async def ingest_from_env(
        source_path: Optional[Path] = None,
        **overrides
    ) -> PipelineResult:
        """
        Ejecuta ingestión usando configuración desde variables de entorno.
        
        Args:
            source_path: Ruta de origen (sobrescribe INGESTION_SOURCE_PATH)
            **overrides: Parámetros adicionales para sobrescribir (max_files, skip_files, etc.)
            
        Returns:
            PipelineResult con estadísticas
            
        Example:
            result = await IngestionService.ingest_from_env(
                source_path=Path("EstimacionPpta/RN-AGU-0567"),
                max_files=10
            )
        """
        config = create_config_from_env()
        
        if source_path:
            config.source_path = source_path
        
        pipeline = DocumentIngestionPipeline(config)
        return await pipeline.execute(config.source_path, **overrides)
    
    @staticmethod
    async def ingest_with_config(
        config: IngestionConfig,
        **overrides
    ) -> PipelineResult:
        """
        Ejecuta ingestión con una configuración específica.
        
        Args:
            config: Configuración completa del pipeline
            **overrides: Parámetros adicionales para sobrescribir
            
        Returns:
            PipelineResult con estadísticas
            
        Example:
            config = IngestionConfig(
                search_endpoint="...",
                search_api_key="...",
                source_path=Path("EstimacionPpta"),
                ...
            )
            result = await IngestionService.ingest_with_config(config)
        """
        pipeline = DocumentIngestionPipeline(config)
        return await pipeline.execute(config.source_path, **overrides)
