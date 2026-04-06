"""
Extractor de texto para archivos Word (.docx) usando python-docx.
"""

from pathlib import Path
from typing import Optional

from src.ingestion.extractors.base_extractor import BaseExtractor, ExtractionResult

try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False


class DocxExtractor(BaseExtractor):
    """Extractor de texto para archivos Word (.docx)."""
    
    def __init__(self, max_paragraphs: int = 500):
        """
        Inicializa el extractor de DOCX.
        
        Args:
            max_paragraphs: Máximo de párrafos a procesar
        """
        self.max_paragraphs = max_paragraphs
    
    def can_extract(self, file_path: Path) -> bool:
        """Verifica si puede procesar DOCX."""
        return DOCX_AVAILABLE and file_path.suffix.lower() in self.supported_extensions
    
    @property
    def supported_extensions(self) -> list[str]:
        """Extensiones soportadas."""
        return [".docx", ".doc"]
    
    def extract(self, file_path: Path, **kwargs) -> ExtractionResult:
        """
        Extrae texto de un archivo Word.
        
        Args:
            file_path: Ruta al archivo Word
            **kwargs: max_paragraphs (opcional) para sobrescribir el default
            
        Returns:
            ExtractionResult con el texto extraído
        """
        if not DOCX_AVAILABLE:
            return ExtractionResult(
                text="",
                success=False,
                error_message="python-docx no está instalado. Instala con: pip install python-docx"
            )
        
        # .doc antiguo no es soportado directamente por python-docx
        if file_path.suffix.lower() == ".doc":
            return ExtractionResult(
                text="",
                success=False,
                error_message="Archivos .doc antiguos no son soportados. Convierte a .docx"
            )
        
        try:
            self.validate_file(file_path)
            
            max_paragraphs = kwargs.get("max_paragraphs", self.max_paragraphs)
            
            doc = docx.Document(file_path)
            paragraphs = []
            
            for idx, para in enumerate(doc.paragraphs):
                if idx >= max_paragraphs:
                    break
                
                text = para.text.strip()
                if text:
                    paragraphs.append(text)
            
            text = '\n'.join(paragraphs)
            
            if len(text.strip()) < 50:
                return ExtractionResult(
                    text="",
                    success=False,
                    error_message=f"Texto extraído muy corto ({len(text)} caracteres)",
                    metadata={"total_paragraphs": len(doc.paragraphs), "paragraphs_read": len(paragraphs)}
                )
            
            return ExtractionResult(
                text=text,
                success=True,
                metadata={
                    "total_paragraphs": len(doc.paragraphs),
                    "paragraphs_read": len(paragraphs),
                    "truncated": len(doc.paragraphs) > max_paragraphs
                }
            )
            
        except Exception as e:
            return ExtractionResult(
                text="",
                success=False,
                error_message=f"Error procesando DOCX: {str(e)}"
            )
