"""
Interface base para clasificadores de documentos.

Define el contrato para sistemas que clasifican documentos
en categorías (doc_type).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class ClassificationResult:
    """Resultado de una clasificación de documento."""
    
    doc_type: str
    """Tipo de documento clasificado."""
    
    confidence: float = 1.0
    """Nivel de confianza de la clasificación (0.0 - 1.0)."""
    
    rationale: Optional[str] = None
    """Explicación/razón de la clasificación."""
    
    metadata: dict = None
    """Metadata adicional de la clasificación."""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseClassifier(ABC):
    """
    Clase base abstracta para clasificadores de documentos.
    
    Los clasificadores pueden usar diferentes estrategias:
    - Basados en reglas (filename patterns)
    - LLM (usando el contenido del documento)
    - ML (modelos entrenados)
    """
    
    @abstractmethod
    async def classify(
        self,
        filename: str,
        content: str,
        **kwargs
    ) -> ClassificationResult:
        """
        Clasifica un documento basándose en su nombre y contenido.
        
        Args:
            filename: Nombre del archivo
            content: Contenido del documento (texto extraído)
            **kwargs: Parámetros adicionales específicos del clasificador
            
        Returns:
            ClassificationResult con el doc_type y metadata
        """
        pass
    
    @property
    @abstractmethod
    def supported_doc_types(self) -> list[str]:
        """
        Lista de tipos de documentos que este clasificador puede identificar.
        
        Returns:
            Lista de doc_types válidos
        """
        pass
