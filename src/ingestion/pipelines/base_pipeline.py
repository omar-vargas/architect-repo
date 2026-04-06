"""
Interface base para pipelines de ingestión.

Define el contrato que deben cumplir todos los pipelines.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Any


@dataclass
class PipelineResult:
    """Resultado de ejecutar un pipeline."""
    
    success: bool
    """Indica si el pipeline se ejecutó exitosamente."""
    
    files_processed: int
    """Número de archivos procesados."""
    
    chunks_generated: int
    """Número total de chunks generados."""
    
    chunks_indexed: int
    """Número de chunks indexados exitosamente."""
    
    errors: List[Dict[str, Any]]
    """Lista de errores encontrados."""
    
    metadata: Dict[str, Any]
    """Metadata adicional del pipeline."""


class BasePipeline(ABC):
    """
    Clase base abstracta para pipelines de ingestión.
    
    Un pipeline orquesta el flujo completo de:
    1. Escaneo de archivos
    2. Extracción de texto
    3. Clasificación
    4. Chunking
    5. Generación de embeddings
    6. Indexación
    """
    
    @abstractmethod
    async def execute(self, source_path: Path, **kwargs) -> PipelineResult:
        """
        Ejecuta el pipeline completo.
        
        Args:
            source_path: Ruta base de los documentos a procesar
            **kwargs: Parámetros adicionales específicos del pipeline
            
        Returns:
            PipelineResult con estadísticas y resultados
        """
        pass
