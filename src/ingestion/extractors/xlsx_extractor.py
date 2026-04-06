"""
Extractor de texto para archivos Excel (.xlsx) usando openpyxl.
"""

from pathlib import Path
from typing import Optional

from src.ingestion.extractors.base_extractor import BaseExtractor, ExtractionResult

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class XlsxExtractor(BaseExtractor):
    """Extractor de texto para archivos Excel (.xlsx)."""
    
    def __init__(self, max_sheets: int = 5, max_rows_per_sheet: int = 200):
        """
        Inicializa el extractor de Excel.
        
        Args:
            max_sheets: Máximo de hojas a procesar
            max_rows_per_sheet: Máximo de filas por hoja
        """
        self.max_sheets = max_sheets
        self.max_rows_per_sheet = max_rows_per_sheet
    
    def can_extract(self, file_path: Path) -> bool:
        """Verifica si puede procesar Excel."""
        return OPENPYXL_AVAILABLE and file_path.suffix.lower() in self.supported_extensions
    
    @property
    def supported_extensions(self) -> list[str]:
        """Extensiones soportadas."""
        return [".xlsx", ".xls"]
    
    def extract(self, file_path: Path, **kwargs) -> ExtractionResult:
        """
        Extrae texto de un archivo Excel.
        
        Args:
            file_path: Ruta al archivo Excel
            **kwargs: max_sheets, max_rows_per_sheet (opcional)
            
        Returns:
            ExtractionResult con el texto extraído
        """
        if not OPENPYXL_AVAILABLE:
            return ExtractionResult(
                text="",
                success=False,
                error_message="openpyxl no está instalado. Instala con: pip install openpyxl"
            )
        
        # .xls antiguo no es soportado por openpyxl
        if file_path.suffix.lower() == ".xls":
            return ExtractionResult(
                text="",
                success=False,
                error_message="Archivos .xls antiguos no son soportados. Convierte a .xlsx"
            )
        
        try:
            self.validate_file(file_path)
            
            max_sheets = kwargs.get("max_sheets", self.max_sheets)
            max_rows = kwargs.get("max_rows_per_sheet", self.max_rows_per_sheet)
            
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            text_parts = []
            sheets_processed = 0
            
            for sheet_name in wb.sheetnames[:max_sheets]:
                ws = wb[sheet_name]
                text_parts.append(f"=== HOJA: {sheet_name} ===")
                sheets_processed += 1
                
                row_count = 0
                for row in ws.iter_rows(max_row=max_rows, values_only=True):
                    row_count += 1
                    # Filtrar celdas None y convertir a string
                    row_text = ' | '.join([str(cell) for cell in row if cell is not None])
                    if row_text.strip():
                        text_parts.append(row_text)
            
            wb.close()
            
            text = '\n'.join(text_parts)
            
            if len(text.strip()) < 50:
                return ExtractionResult(
                    text="",
                    success=False,
                    error_message=f"Texto extraído muy corto ({len(text)} caracteres)",
                    metadata={"total_sheets": len(wb.sheetnames), "sheets_read": sheets_processed}
                )
            
            return ExtractionResult(
                text=text,
                success=True,
                metadata={
                    "total_sheets": len(wb.sheetnames),
                    "sheets_read": sheets_processed,
                    "truncated": len(wb.sheetnames) > max_sheets
                }
            )
            
        except Exception as e:
            return ExtractionResult(
                text="",
                success=False,
                error_message=f"Error procesando Excel: {str(e)}"
            )
