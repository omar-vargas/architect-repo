"""
Interface base para extractores de texto de documentos.

Define el contrato que deben cumplir todos los extractores
(PDF, DOCX, XLSX, etc.).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class ExtractionResult:
    """Resultado de una extracción de texto."""
    
    text: str
    """Texto extraído del documento."""
    
    success: bool
    """Indica si la extracción fue exitosa."""
    
    error_message: Optional[str] = None
    """Mensaje de error si la extracción falló."""
    
    metadata: dict = None
    """Metadata adicional del documento (páginas, hojas, etc.)."""
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class BaseExtractor(ABC):
    """
    Clase base abstracta para todos los extractores de texto.
    
    Cada tipo de documento (PDF, DOCX, XLSX) debe implementar
    esta interface.
    """
    
    @abstractmethod
    def can_extract(self, file_path: Path) -> bool:
        """
        Verifica si este extractor puede procesar el archivo.
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            True si puede procesar el archivo, False en caso contrario
        """
        pass
    
    @abstractmethod
    def extract(self, file_path: Path, **kwargs) -> ExtractionResult:
        """
        Extrae texto del archivo.
        
        Args:
            file_path: Ruta al archivo a procesar
            **kwargs: Parámetros adicionales específicos del extractor
            
        Returns:
            ExtractionResult con el texto extraído o error
        """
        pass
    
    @property
    @abstractmethod
    def supported_extensions(self) -> list[str]:
        """
        Lista de extensiones soportadas por este extractor.
        
        Returns:
            Lista de extensiones (ej: ['.pdf'])
        """
        pass
    
    def validate_file(self, file_path: Path) -> None:
        """
        Valida que el archivo existe y es accesible.
        
        Args:
            file_path: Ruta al archivo
            
        Raises:
            FileNotFoundError: Si el archivo no existe
            ValueError: Si el archivo no es válido
        """
        if not file_path.exists():
            raise FileNotFoundError(f"El archivo no existe: {file_path}")
        
        if not file_path.is_file():
            raise ValueError(f"La ruta no es un archivo: {file_path}")
        
        if file_path.suffix.lower() not in self.supported_extensions:
            raise ValueError(
                f"Extensión no soportada: {file_path.suffix}. "
                f"Extensiones soportadas: {self.supported_extensions}"
            )
