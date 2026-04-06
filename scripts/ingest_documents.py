"""
CLI modular para ingestión de documentos a Azure AI Search.

Script principal que usa el pipeline de ingestión refactorizado.

Uso:
    # Indexar toda la carpeta EstimacionPpta
    python scripts/ingest_documents.py --source EstimacionPpta

    # Indexar solo una subcarpeta
    python scripts/ingest_documents.py --source "EstimacionPpta/RN-AGU-0567*"

    # Dry run (solo listar)
    python scripts/ingest_documents.py --source EstimacionPpta --dry-run

    # Limitar archivos
    python scripts/ingest_documents.py --source EstimacionPpta --max-files 10
"""

import asyncio
import argparse
import sys
from pathlib import Path

# Agregar raíz al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.services.ingestion_service import IngestionService


async def main():
    """Función principal del CLI."""
    
    parser = argparse.ArgumentParser(
        description="Ingestión modular de documentos a Azure AI Search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Indexar toda la carpeta EstimacionPpta
  python scripts/ingest_documents.py --source EstimacionPpta
  
  # Indexar solo una subcarpeta específica
  python scripts/ingest_documents.py --source "EstimacionPpta/RN-AGU-0567 - Modelo Prediccion Fallas Tuberías  Alcantarillado"
  
  # Indexar con límite de archivos
  python scripts/ingest_documents.py --source EstimacionPpta --max-files 20
  
  # Saltar archivos ya procesados
  python scripts/ingest_documents.py --source EstimacionPpta --skip-files 50
  
  # Dry run (solo listar archivos)
  python scripts/ingest_documents.py --source EstimacionPpta --dry-run
  
  # Procesar solo PDFs
  python scripts/ingest_documents.py --source EstimacionPpta --extensions .pdf
        """
    )
    
    parser.add_argument(
        "--source",
        "-s",
        type=str,
        help="Ruta base de documentos a procesar (sobrescribe INGESTION_SOURCE_PATH)"
    )
    
    parser.add_argument(
        "--max-files",
        type=int,
        help="Máximo de archivos a procesar (None = sin límite)"
    )
    
    parser.add_argument(
        "--skip-files",
        type=int,
        default=0,
        help="Número de archivos a saltar (para reanudar)"
    )
    
    parser.add_argument(
        "--extensions",
        nargs="+",
        help="Extensiones a procesar (ej: .pdf .docx .xlsx)"
    )
    
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Solo listar archivos sin procesar/indexar"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        default=True,
        help="Imprimir mensajes detallados (default: True)"
    )
    
    parser.add_argument(
        "--quiet",
        "-q",
        action="store_true",
        help="Modo silencioso (sin mensajes)"
    )
    
    args = parser.parse_args()
    
    # Preparar overrides
    overrides = {}
    
    if args.max_files is not None:
        overrides["max_files"] = args.max_files
    
    if args.skip_files:
        overrides["skip_files"] = args.skip_files
    
    if args.dry_run:
        overrides["dry_run"] = True
    
    # Source path
    source_path = None
    if args.source:
        source_path = Path(args.source)
        if not source_path.exists():
            print(f"[X] Error: La ruta '{args.source}' no existe")
            return 1
    
    try:
        # Ejecutar ingestión
        result = await IngestionService.ingest_from_env(
            source_path=source_path,
            **overrides
        )
        
        # Resultado final
        if result.success:
            if not args.quiet:
                print(f"\n[OK] Ingestión completada exitosamente")
                print(f"     Archivos: {result.files_processed}")
                print(f"     Chunks generados: {result.chunks_generated}")
                print(f"     Chunks indexados: {result.chunks_indexed}")
            return 0
        else:
            if not args.quiet:
                print(f"\n[X] Ingestión completada con errores")
                print(f"     Archivos: {result.files_processed}")
                print(f"     Errores: {len(result.errors)}")
            return 1
    
    except Exception as e:
        print(f"\n[X] Error fatal: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
