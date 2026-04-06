"""
Extractor de texto para archivos PDF usando pypdf.
"""

from pathlib import Path
from typing import Optional

from src.ingestion.extractors.base_extractor import BaseExtractor, ExtractionResult

try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False


class PDFExtractor(BaseExtractor):
    """Extractor de texto para archivos PDF."""
    
    def __init__(self, max_pages: int = 50):
        """
        Inicializa el extractor de PDF.
        
        Args:
            max_pages: Máximo de páginas a procesar (para prevenir archivos enormes)
        """
        self.max_pages = max_pages
    
    def can_extract(self, file_path: Path) -> bool:
        """Verifica si puede procesar PDFs."""
        return PYPDF_AVAILABLE and file_path.suffix.lower() in self.supported_extensions
    
    @property
    def supported_extensions(self) -> list[str]:
        """Extensiones soportadas."""
        return [".pdf"]
    
    def extract(self, file_path: Path, **kwargs) -> ExtractionResult:
        """
        Extrae texto de un archivo PDF.
        
        Args:
            file_path: Ruta al archivo PDF
            **kwargs: max_pages (opcional) para sobrescribir el default
            
        Returns:
            ExtractionResult con el texto extraído
        """
        if not PYPDF_AVAILABLE:
            return ExtractionResult(
                text="",
                success=False,
                error_message="pypdf no está instalado. Instala con: pip install pypdf"
            )
        
        try:
            self.validate_file(file_path)
            
            max_pages = kwargs.get("max_pages", self.max_pages)
            text_parts = []
            
            with open(file_path, 'rb') as f:
                reader = pypdf.PdfReader(f)
                total_pages = len(reader.pages)
                pages_to_read = min(total_pages, max_pages)
                
                for page_num in range(pages_to_read):
                    try:
                        page = reader.pages[page_num]
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                    except Exception as e:
                        # Continuar con la siguiente página si una falla
                        print(f"[!] Error en página {page_num + 1}: {e}")
                        continue
            
            text = '\n'.join(text_parts)
            
            if len(text.strip()) < 50:
                return ExtractionResult(
                    text="",
                    success=False,
                    error_message=f"Texto extraído muy corto ({len(text)} caracteres)",
                    metadata={"total_pages": total_pages, "pages_read": pages_to_read}
                )
            
            return ExtractionResult(
                text=text,
                success=True,
                metadata={
                    "total_pages": total_pages,
                    "pages_read": pages_to_read,
                    "truncated": total_pages > max_pages
                }
            )
            
        except Exception as e:
            return ExtractionResult(
                text="",
                success=False,
                error_message=f"Error procesando PDF: {str(e)}"
            )
