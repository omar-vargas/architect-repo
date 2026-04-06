"""
Interface base para chunkers (divisores de texto).

Define el contrato para sistemas que dividen texto largo
en fragmentos manejables (chunks).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


@dataclass
class ChunkResult:
    """Resultado de un proceso de chunking."""
    
    chunks: List[str]
    """Lista de fragmentos de texto."""
    
    total_chunks: int
    """Número total de chunks generados."""
    
    metadata: dict = None
    """Metadata adicional del chunking."""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        
        if self.total_chunks == 0:
            self.total_chunks = len(self.chunks)


class BaseChunker(ABC):
    """
    Clase base abstracta para chunkers.
    
    Los chunkers pueden usar diferentes estrategias:
    - Overlap fijo (palabras)
    - Semántico (por párrafos/secciones)
    - Por tokens (para LLMs)
    """
    
    @abstractmethod
    def chunk(
        self,
        text: str,
        chunk_size: int,
        overlap: int = 0,
        **kwargs
    ) -> ChunkResult:
        """
        Divide el texto en chunks.
        
        Args:
            text: Texto a dividir
            chunk_size: Tamaño deseado de cada chunk (en unidades específicas)
            overlap: Overlap entre chunks (en unidades específicas)
            **kwargs: Parámetros adicionales específicos del chunker
            
        Returns:
            ChunkResult con los chunks generados
        """
        pass
    
    @property
    @abstractmethod
    def unit_type(self) -> str:
        """
        Tipo de unidad que usa este chunker.
        
        Returns:
            Tipo de unidad (ej: 'words', 'tokens', 'characters')
        """
        pass
