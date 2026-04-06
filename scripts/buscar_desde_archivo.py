"""Script simple para hacer búsqueda RAG usando un archivo de texto.

Este script solo hace la búsqueda en Azure Search (RAG) sin ejecutar
los agentes completos. Útil para probar qué documentos recupera el sistema.
"""

import argparse
import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from openai import AsyncAzureOpenAI
from src.config.settings import load_settings
from src.infrastructure.azure_search_service import (
    AzureSearchService,
    AzureSearchSettings,
)


def leer_archivo(archivo_path: str) -> str:
    """Lee archivo de texto."""
    path = Path(archivo_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Archivo no encontrado: {archivo_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        contenido = f.read()
    
    print(f"\n[OK] Archivo leido: {archivo_path}")
    print(f"     Longitud: {len(contenido)} caracteres")
    
    return contenido


def extraer_resumen(contenido: str, max_chars: int = 500) -> str:
    """Extrae un resumen conciso del contenido."""
    # Tomar primeras líneas sustanciales
    lineas = [l.strip() for l in contenido.split('\n') if l.strip()]
    resumen = ' '.join(lineas[:5])[:max_chars]
    
    return resumen


async def buscar_con_keywords(
    query: str,
    search_service: AzureSearchService,
    top_k: int = 5,
) -> list:
    """Búsqueda por keywords."""
    print("\n--- BUSQUEDA POR KEYWORDS ---")
    print(f"Query: '{query[:100]}...'")
    
    results = await search_service.keyword_search(
        query=query,
        top_k=top_k,
        filters={"doc_type": "pliego_condiciones"},  # Solo pliegos
    )
    
    return results


async def buscar_con_vectores(
    query: str,
    openai_client: AsyncAzureOpenAI,
    embedding_deployment: str,
    search_service: AzureSearchService,
    top_k: int = 5,
) -> list:
    """Búsqueda vectorial."""
    print("\n--- BUSQUEDA VECTORIAL (RAG) ---")
    print(f"Query: '{query[:100]}...'")
    
    # 1. Generar embedding
    print("\n[*] Generando embedding...")
    response = await openai_client.embeddings.create(
        input=query,
        model=embedding_deployment,
    )
    embedding = response.data[0].embedding
    print(f"[OK] Embedding generado: {len(embedding)} dimensiones")
    
    # 2. Búsqueda vectorial
    print("[*] Buscando documentos similares...")
    
    from azure.search.documents.models import VectorizedQuery
    
    vector_query = VectorizedQuery(
        vector=embedding,
        k_nearest_neighbors=top_k,
        fields="chunk_vector",
    )
    
    # Búsqueda solo vectorial con filtro de doc_type
    filter_expr = "doc_type eq 'pliego_condiciones'"
    
    results_raw = await search_service._client.search(
        search_text=None,
        vector_queries=[vector_query],
        top=top_k,
        filter=filter_expr,
    )
    
    results = []
    async for result in results_raw:
        results.append(search_service._to_domain_model(result))
    
    return results


def mostrar_resultados(results: list, titulo: str = "RESULTADOS"):
    """Muestra resultados de búsqueda."""
    print(f"\n{'='*80}")
    print(f"{titulo}")
    print(f"{'='*80}")
    print(f"Encontrados: {len(results)} documentos\n")
    
    for i, result in enumerate(results, 1):
        print(f"\n[{i}] {result.title}")
        print(f"    Score: {result.score:.4f}")
        
        if result.metadata:
            doc_type = result.metadata.get('doc_type', 'N/A')
            process_id = result.metadata.get('process_id', 'N/A')
            print(f"    Tipo: {doc_type}")
            print(f"    Proceso: {process_id}")
        
        # Preview del contenido
        preview = result.content[:200] + "..." if len(result.content) > 200 else result.content
        print(f"    Preview: {preview}")
    
    # Estadísticas
    if results:
        avg_score = sum(r.score for r in results) / len(results)
        print(f"\n[STATS] Score promedio: {avg_score:.4f}")
        print(f"[STATS] Score maximo: {max(r.score for r in results):.4f}")


async def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Busqueda RAG usando archivo de texto",
    )
    
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Archivo de texto con descripcion del proyecto"
    )
    
    parser.add_argument(
        "--top",
        "-t",
        type=int,
        default=5,
        help="Numero de resultados (default: 5)"
    )
    
    parser.add_argument(
        "--mode",
        choices=["keywords", "vectorial", "ambos"],
        default="ambos",
        help="Tipo de busqueda (default: ambos)"
    )
    
    args = parser.parse_args()
    
    try:
        print("="*80)
        print("BUSQUEDA RAG - RECUPERACION DE DOCUMENTOS RELEVANTES")
        print("="*80)
        
        # 1. Leer archivo
        contenido = leer_archivo(args.input)
        
        # 2. Extraer query
        query = extraer_resumen(contenido, max_chars=500)
        print(f"\n[INFO] Query para RAG:\n{query}")
        
        # 3. Configurar servicios
        settings = load_settings()
        
        search_settings = AzureSearchSettings(
            endpoint=settings.azure_search.endpoint,
            api_key=settings.azure_search.api_key,
            index_name=settings.azure_search.index_name,
        )
        
        search_service = AzureSearchService(settings=search_settings)
        
        # 4. Ejecutar búsquedas
        if args.mode in ["keywords", "ambos"]:
            results_kw = await buscar_con_keywords(query, search_service, args.top)
            mostrar_resultados(results_kw, "RESULTADOS - KEYWORDS")
        
        if args.mode in ["vectorial", "ambos"]:
            openai_client = AsyncAzureOpenAI(
                api_key=settings.azure_openai.api_key,
                api_version=settings.azure_openai.embedding_api_version,
                azure_endpoint=settings.azure_openai.endpoint,
            )
            
            results_vec = await buscar_con_vectores(
                query,
                openai_client,
                settings.azure_openai.embedding_deployment_name,
                search_service,
                args.top
            )
            mostrar_resultados(results_vec, "RESULTADOS - VECTORIAL (RAG)")
            
            await openai_client.close()
        
        await search_service.close()
        
        print("\n" + "="*80)
        print("[OK] Busqueda completada")
        print("="*80)
        
        return 0
    
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
