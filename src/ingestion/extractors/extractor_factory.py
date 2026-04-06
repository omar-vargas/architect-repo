"""
Factory para crear extractores según el tipo de archivo.
"""

from pathlib import Path
from typing import Optional

from src.ingestion.extractors.base_extractor import BaseExtractor
from src.ingestion.extractors.pdf_extractor import PDFExtractor
from src.ingestion.extractors.docx_extractor import DocxExtractor
from src.ingestion.extractors.xlsx_extractor import XlsxExtractor


class ExtractorFactory:
    """
    Factory para obtener el extractor adecuado según la extensión del archivo.
    """
    
    def __init__(
        self,
        pdf_max_pages: int = 50,
        docx_max_paragraphs: int = 500,
        xlsx_max_sheets: int = 5,
        xlsx_max_rows: int = 200
    ):
        """
        Inicializa la factory con los extractores disponibles.
        
        Args:
            pdf_max_pages: Máximo de páginas para PDFs
            docx_max_paragraphs: Máximo de párrafos para Word
            xlsx_max_sheets: Máximo de hojas para Excel
            xlsx_max_rows: Máximo de filas por hoja en Excel
        """
        self._extractors = {
            ".pdf": PDFExtractor(max_pages=pdf_max_pages),
            ".docx": DocxExtractor(max_paragraphs=docx_max_paragraphs),
            ".doc": DocxExtractor(max_paragraphs=docx_max_paragraphs),
            ".xlsx": XlsxExtractor(max_sheets=xlsx_max_sheets, max_rows_per_sheet=xlsx_max_rows),
            ".xls": XlsxExtractor(max_sheets=xlsx_max_sheets, max_rows_per_sheet=xlsx_max_rows),
        }
    
    def get_extractor(self, file_path: Path) -> Optional[BaseExtractor]:
        """
        Obtiene el extractor apropiado para un archivo.
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            Extractor apropiado o None si no hay extractor disponible
        """
        extension = file_path.suffix.lower()
        return self._extractors.get(extension)
    
    def can_extract(self, file_path: Path) -> bool:
        """
        Verifica si hay un extractor disponible para el archivo.
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            True si hay un extractor disponible y funcional
        """
        extractor = self.get_extractor(file_path)
        if extractor is None:
            return False
        return extractor.can_extract(file_path)
    
    @property
    def supported_extensions(self) -> list[str]:
        """
        Lista de todas las extensiones soportadas por la factory.
        
        Returns:
            Lista de extensiones
        """
        return list(self._extractors.keys())
