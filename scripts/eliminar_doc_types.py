"""Eliminar doc_types específicos del índice Azure Search.

⚠️ CUIDADO: Este script ELIMINA datos permanentemente.
Siempre ejecuta primero con --dry-run para verificar qué se eliminará.
"""

import asyncio
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.aio import SearchClient
from src.config.settings import load_settings


async def eliminar_doc_types(doc_types_to_delete: List[str], dry_run: bool = True, auto_confirm: bool = False):
    """
    Elimina chunks de doc_types específicos del índice.
    
    Args:
        doc_types_to_delete: Lista de doc_types a eliminar (ej: ["pliego_condiciones", "anexo_tecnico"])
        dry_run: Si True, solo simula (no elimina realmente)
    """
    
    settings = load_settings()
    search_settings = settings.azure_search
    
    credential = AzureKeyCredential(search_settings.api_key)
    client = SearchClient(
        endpoint=search_settings.endpoint,
        index_name=search_settings.index_name,
        credential=credential
    )
    
    modo = "[?] [SIMULACION DRY-RUN]" if dry_run else "[!] [ELIMINACION REAL]"
    print(f"\n{modo}")
    print("=" * 80)
    print(f"[*] Indice: {search_settings.index_name}")
    print(f"[X] Doc types a eliminar: {', '.join(doc_types_to_delete)}")
    print("=" * 80)
    
    if not dry_run:
        print("\n[!!] ATENCION! Estas a punto de ELIMINAR datos PERMANENTEMENTE.")
        print("   Esta operacion NO se puede deshacer.")
        
        if auto_confirm:
            print("\n   [OK] Auto-confirmacion activada. Procediendo...")
            respuesta = "SI ELIMINAR"
        else:
            respuesta = input("\n   Estas SEGURO? Escribe 'SI ELIMINAR' para continuar: ")
        
        if respuesta != "SI ELIMINAR":
            print("\n[X] Operacion cancelada por el usuario.")
            await client.close()
            return
        
        print("\n[OK] Confirmacion recibida. Procediendo con eliminacion...\n")
    
    total_deleted = 0
    total_errors = 0
    
    try:
        for doc_type in doc_types_to_delete:
            print(f"\n{'-'*80}")
            print(f"[+] Procesando doc_type: '{doc_type}'")
            print(f"{'-'*80}")
            
            # Buscar documentos de este tipo
            print(f"  [*] Buscando chunks...")
            
            results = await client.search(
                search_text="*",
                filter=f"doc_type eq '{doc_type}'",
                select=["id", "doc_id", "process_id", "doc_name"],
                top=1000,  # Ajustar según sea necesario
            )
            
            # Colectar IDs para eliminar
            ids_to_delete = []
            process_ids = set()
            doc_ids = set()
            
            async for result in results:
                ids_to_delete.append(result["id"])
                process_ids.add(result.get("process_id", "unknown"))
                doc_ids.add(result.get("doc_id", "unknown"))
            
            if not ids_to_delete:
                print(f"  [i] No se encontraron chunks con doc_type='{doc_type}'")
                continue
            
            print(f"  [OK] Encontrados:")
            print(f"     - {len(ids_to_delete):,} chunks")
            print(f"     - {len(doc_ids):,} documentos unicos")
            print(f"     - {len(process_ids):,} procesos")
            
            if not dry_run:
                # Eliminar en lotes de 1000 (límite de Azure Search)
                batch_size = 1000
                batches_total = (len(ids_to_delete) + batch_size - 1) // batch_size
                
                print(f"\n  [X] Eliminando en {batches_total} lotes...")
                
                for i in range(0, len(ids_to_delete), batch_size):
                    batch = ids_to_delete[i:i+batch_size]
                    batch_num = i // batch_size + 1
                    
                    try:
                        documents_to_delete = [{"id": doc_id} for doc_id in batch]
                        result = await client.delete_documents(documents=documents_to_delete)
                        print(f"     [OK] Lote {batch_num}/{batches_total}: {len(batch):,} chunks eliminados")
                    except Exception as e:
                        print(f"     [X] Error en lote {batch_num}: {e}")
                        total_errors += len(batch)
                
                total_deleted += len(ids_to_delete)
                print(f"\n  [OK] ELIMINADOS: {len(ids_to_delete):,} chunks de '{doc_type}'")
            else:
                print(f"\n  [?] [DRY-RUN] Se eliminarian {len(ids_to_delete):,} chunks")
                total_deleted += len(ids_to_delete)
        
        # Resumen final
        print(f"\n{'='*80}")
        print(f"[*] RESUMEN FINAL")
        print(f"{'='*80}")
        
        if dry_run:
            print(f"  [?] [SIMULACION] Se eliminarian: {total_deleted:,} chunks")
            print(f"\n  [>] Para ejecutar la eliminacion REAL:")
            print(f"     python scripts/eliminar_doc_types.py --doc-types {' '.join(doc_types_to_delete)} --no-dry-run")
        else:
            print(f"  [OK] Chunks eliminados: {total_deleted:,}")
            if total_errors > 0:
                print(f"  [X] Errores: {total_errors:,} chunks no se pudieron eliminar")
            print(f"\n  [OK] Operacion completada exitosamente!")
        
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n[X] Error durante la operacion: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Elimina doc_types específicos del índice Azure Search",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Simular eliminación (recomendado primero):
  python scripts/eliminar_doc_types.py --doc-types pliego_condiciones
  
  # Eliminar REALMENTE (⚠️ CUIDADO):
  python scripts/eliminar_doc_types.py --doc-types pliego_condiciones --no-dry-run
  
  # Eliminar múltiples categorías:
  python scripts/eliminar_doc_types.py --doc-types pliego_condiciones anexo_tecnico --no-dry-run
        """
    )
    
    parser.add_argument(
        "--doc-types",
        nargs="+",
        default=["pliego_condiciones"],
        help="Doc types a eliminar (separados por espacio). Default: pliego_condiciones"
    )
    parser.add_argument(
        "--no-dry-run",
        action="store_true",
        help="⚠️ Ejecutar eliminación REAL (por defecto es simulación segura)"
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirmar automáticamente (sin pedir input interactivo)"
    )
    
    args = parser.parse_args()
    
    print("\n[!] ELIMINADOR DE DOC_TYPES")
    
    asyncio.run(eliminar_doc_types(
        doc_types_to_delete=args.doc_types,
        dry_run=not args.no_dry_run,
        auto_confirm=args.confirm
    ))
