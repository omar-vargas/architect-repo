"""
Script para construir soluciones consolidadas (Global Solutions).

Este script:
1. Lista process_id existentes en coa-propuestas-dev
2. Para cada process_id, recupera chunks top-k por categorías (utility_class)
3. Usa LLM para construir un SolutionRecord estructurado
4. Genera embedding del summary_text
5. Sube al índice coa-soluciones-dev
"""

import asyncio
import json
import sys
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.aio import SearchClient as AsyncSearchClient
from openai import AsyncAzureOpenAI
import os

from scripts.azure_search_env import load_azure_search_from_env


# Categorías de chunks a recuperar por proceso
UTILITY_CATEGORIES = {
    "arquitectura": ["propuesta_tecnica", "arquitectura_solucion"],
    "infraestructura": ["propuesta_tecnica", "documento_tecnico"],
    "datos": ["propuesta_tecnica", "documento_tecnico"],
    "integraciones": ["propuesta_tecnica", "documento_tecnico"],
    "seguridad": ["propuesta_tecnica", "documento_tecnico"],
    "esfuerzo": ["estimacion_esfuerzo", "formulario_tecnico"]
}


async def generar_embedding(text: str, openai_client: AsyncAzureOpenAI, deployment: str) -> List[float]:
    """Genera embedding para un texto."""
    try:
        response = await openai_client.embeddings.create(
            input=text[:8000],
            model=deployment
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"[X] Error generando embedding: {e}")
        return [0.0] * 1536


def sanitize_solution_id(process_id: str) -> str:
    """
    Crea un solution_id válido para Azure Search.
    
    Azure Search keys solo permiten: letras, dígitos, _, -, =
    Estrategia: usar hash MD5 del process_id para garantizar unicidad y validez.
    """
    # Generar hash MD5 (siempre ASCII válido)
    hash_id = hashlib.md5(process_id.encode('utf-8')).hexdigest()[:16]
    
    # Limpiar process_id para usar como prefijo legible (opcional)
    clean_id = ''.join(c if c.isalnum() or c in '-_' else '_' for c in process_id)
    clean_id = clean_id[:30]  # Limitar longitud
    
    return f"sol-{clean_id}-{hash_id}"


async def listar_process_ids(search_client: SearchClient) -> List[str]:
    """Lista todos los process_id únicos del índice coa-propuestas-dev."""
    print("[*] Listando process_id del indice coa-propuestas-dev...")
    
    process_ids = set()
    results = search_client.search(
        search_text="*",
        select="process_id",
        top=1000  # Ajustar si hay más de 1000 procesos
    )
    
    for doc in results:
        if doc.get("process_id"):
            process_ids.add(doc["process_id"])
    
    process_ids_list = sorted(list(process_ids))
    print(f"[OK] Encontrados {len(process_ids_list)} process_id unicos")
    return process_ids_list


async def recuperar_chunks_por_categoria(
    search_client: SearchClient,
    process_id: str,
    top_k: int = 5
) -> Dict[str, List[Dict]]:
    """
    Recupera top-k chunks por categoría para un process_id.
    
    Returns:
        Dict con categorías como keys y listas de chunks como values.
    """
    chunks_por_categoria = {}
    
    for categoria, doc_types in UTILITY_CATEGORIES.items():
        # Construir filtro para doc_types
        doc_type_filters = " or ".join([f"doc_type eq '{dt}'" for dt in doc_types])
        filter_expr = f"process_id eq '{process_id}' and ({doc_type_filters})"
        
        try:
            results = search_client.search(
                search_text="*",
                filter=filter_expr,
                select="doc_name,doc_type,chunk_text,utility_class",
                top=top_k,
                order_by=["chunk_index asc"]
            )
            
            chunks = []
            for doc in results:
                chunks.append({
                    "doc_name": doc.get("doc_name", ""),
                    "doc_type": doc.get("doc_type", ""),
                    "chunk_text": doc.get("chunk_text", ""),
                    "utility_class": doc.get("utility_class", "")
                })
            
            chunks_por_categoria[categoria] = chunks
        
        except Exception as e:
            print(f"    [X] Error recuperando chunks para categoria '{categoria}': {e}")
            chunks_por_categoria[categoria] = []
    
    return chunks_por_categoria


async def construir_solution_record_con_llm(
    process_id: str,
    chunks_por_categoria: Dict[str, List[Dict]],
    openai_client: AsyncAzureOpenAI,
    llm_deployment: str
) -> Optional[Dict[str, Any]]:
    """
    Usa un LLM para construir un SolutionRecord estructurado.
    
    Returns:
        Dict con campos: capabilities, pattern_ids, canonical_architecture_json, summary_text, source_refs
    """
    
    # Construir contexto para el LLM
    contexto_chunks = []
    source_refs = []
    doc_types_included = set()
    
    for categoria, chunks in chunks_por_categoria.items():
        if chunks:
            contexto_chunks.append(f"\n=== CATEGORIA: {categoria.upper()} ===")
            for chunk in chunks:
                contexto_chunks.append(f"\nDocumento: {chunk['doc_name']} ({chunk['doc_type']})")
                contexto_chunks.append(f"Contenido: {chunk['chunk_text'][:500]}...")  # Limitar para no exceder tokens
                source_refs.append(chunk['doc_name'])
                doc_types_included.add(chunk['doc_type'])
    
    contexto_completo = "\n".join(contexto_chunks)
    
    # Prompt para el LLM
    system_prompt = """Eres un arquitecto de soluciones experto. Tu tarea es analizar información técnica de un proceso/proyecto y construir un registro consolidado de solución.

ENTRADA: Chunks de documentos técnicos agrupados por categorías (arquitectura, infraestructura, datos, integraciones, seguridad, esfuerzo).

SALIDA: JSON estructurado con:
1. capabilities: Lista de capacidades técnicas de la solución (máx 10)
2. pattern_ids: Lista de IDs de patrones arquitectónicos aplicables (ej: "microservices-api-gateway", "event-driven-architecture", "serverless-backend", "data-lake-analytics", "cicd-devops-pipeline", "real-time-streaming")
3. canonical_architecture_json: JSON con estructura arquitectónica canónica:
   {
     "layers": ["presentation", "business_logic", "data_access", "infrastructure"],
     "components": [{"name": "...", "type": "...", "layer": "..."}],
     "integrations": [{"source": "...", "target": "...", "protocol": "..."}]
   }
4. summary_text: Resumen ejecutivo de la solución (150-300 palabras)

RESPONDE SOLO CON JSON VÁLIDO, sin markdown."""

    user_prompt = f"""Analiza esta información del proceso '{process_id}' y construye el SolutionRecord:

{contexto_completo[:12000]}  # Limitar a ~12k chars para no exceder tokens

Genera el JSON con capabilities, pattern_ids, canonical_architecture_json y summary_text."""

    try:
        response = await openai_client.chat.completions.create(
            model=llm_deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.3,
            max_tokens=2000
        )
        
        raw_response = response.choices[0].message.content.strip()
        
        # Limpiar markdown si existe
        if raw_response.startswith("```"):
            lines = raw_response.split('\n')
            raw_response = '\n'.join([l for l in lines if not l.startswith("```")])
        
        # Parsear JSON
        solution_record = json.loads(raw_response)
        
        # Agregar metadatos
        solution_record["source_refs"] = list(set(source_refs))  # Únicos
        solution_record["doc_types_included"] = list(doc_types_included)
        solution_record["total_chunks_processed"] = sum(len(chunks) for chunks in chunks_por_categoria.values())
        
        return solution_record
    
    except Exception as e:
        print(f"    [X] Error construyendo SolutionRecord con LLM: {e}")
        return None


async def build_global_solutions(
    max_processes: Optional[int] = None,
    top_k_chunks: int = 5
):
    """
    Construye soluciones consolidadas y las sube a coa-soluciones-dev.
    
    Args:
        max_processes: Máximo de procesos a procesar (None = todos)
        top_k_chunks: Cantidad de chunks a recuperar por categoría
    """
    
    SEARCH_ENDPOINT, SEARCH_API_KEY = load_azure_search_from_env()
    SOURCE_INDEX = "coa-propuestas-dev"
    TARGET_INDEX = "coa-soluciones-dev"
    
    # Configuración Azure OpenAI
    OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    LLM_DEPLOYMENT = os.getenv("AZURE_OPENAI_LLM_DEPLOYMENT_NAME", "gpt-4.1-CoA")
    EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME", "text-embedding-ada-002")
    
    print("=" * 80)
    print("CONSTRUCCION DE SOLUCIONES GLOBALES CONSOLIDADAS")
    print("=" * 80)
    print(f"[*] Indice origen: {SOURCE_INDEX}")
    print(f"[*] Indice destino: {TARGET_INDEX}")
    print(f"[*] Top-K chunks/categoria: {top_k_chunks}")
    print(f"[*] Max procesos: {'TODOS' if max_processes is None else max_processes}")
    print("=" * 80)
    print()
    
    # Inicializar clientes
    credential = AzureKeyCredential(SEARCH_API_KEY)
    
    source_client = SearchClient(
        endpoint=SEARCH_ENDPOINT,
        index_name=SOURCE_INDEX,
        credential=credential
    )
    
    target_client = AsyncSearchClient(
        endpoint=SEARCH_ENDPOINT,
        index_name=TARGET_INDEX,
        credential=credential
    )
    
    openai_client = AsyncAzureOpenAI(
        api_key=OPENAI_API_KEY,
        api_version=OPENAI_API_VERSION,
        azure_endpoint=OPENAI_ENDPOINT,
    )
    
    try:
        # 1. Listar process_ids
        process_ids = await listar_process_ids(source_client)
        
        if max_processes:
            process_ids = process_ids[:max_processes]
            print(f"[*] Procesando solo los primeros {max_processes} procesos")
        
        print()
        
        # 2. Procesar cada process_id
        solutions_to_upload = []
        
        for idx, process_id in enumerate(process_ids, 1):
            print(f"[{idx}/{len(process_ids)}] Procesando: {process_id}")
            
            # Recuperar chunks
            print(f"    [*] Recuperando chunks top-{top_k_chunks} por categoria...")
            chunks_por_categoria = await recuperar_chunks_por_categoria(
                source_client,
                process_id,
                top_k=top_k_chunks
            )
            
            # Resumen de chunks recuperados
            total_chunks = sum(len(chunks) for chunks in chunks_por_categoria.values())
            print(f"    [OK] {total_chunks} chunks recuperados")
            
            if total_chunks == 0:
                print(f"    [!] No hay chunks para este proceso, saltando...")
                continue
            
            # Construir SolutionRecord con LLM
            print(f"    [*] Construyendo SolutionRecord con LLM...")
            solution_record = await construir_solution_record_con_llm(
                process_id,
                chunks_por_categoria,
                openai_client,
                LLM_DEPLOYMENT
            )
            
            if not solution_record:
                print(f"    [X] Fallo al construir SolutionRecord, saltando...")
                continue
            
            print(f"    [OK] SolutionRecord construido")
            print(f"         Capabilities: {len(solution_record.get('capabilities', []))}")
            print(f"         Patterns: {', '.join(solution_record.get('pattern_ids', []))}")
            
            # Generar embedding del summary_text
            print(f"    [*] Generando embedding...")
            summary_text = solution_record.get("summary_text", "")
            embedding = await generar_embedding(summary_text, openai_client, EMBEDDING_DEPLOYMENT)
            
            # Construir documento para indexar
            # Usar hash MD5 para garantizar ID válido en Azure Search
            solution_id = sanitize_solution_id(process_id)
            
            document = {
                "solution_id": solution_id,
                "process_id": process_id,
                "capabilities": solution_record.get("capabilities", []),
                "pattern_ids": solution_record.get("pattern_ids", []),
                "canonical_architecture_json": json.dumps(
                    solution_record.get("canonical_architecture_json", {}),
                    ensure_ascii=False
                ),
                "summary_text": summary_text,
                "source_refs": solution_record.get("source_refs", []),
                "doc_types_included": solution_record.get("doc_types_included", []),
                "total_chunks_processed": solution_record.get("total_chunks_processed", 0),
                "created_at": datetime.utcnow().isoformat(),
                "solution_vector": embedding
            }
            
            solutions_to_upload.append(document)
            print(f"    [OK] Solucion preparada para indexar")
            print()
        
        # 3. Subir a Azure Search
        if solutions_to_upload:
            print("=" * 80)
            print(f"[*] Subiendo {len(solutions_to_upload)} soluciones a {TARGET_INDEX}...")
            print("=" * 80)
            
            result = await target_client.upload_documents(documents=solutions_to_upload)
            
            succeeded = sum(1 for r in result if r.succeeded)
            failed = len(result) - succeeded
            
            print()
            print("=" * 80)
            print("[*] RESUMEN FINAL")
            print("=" * 80)
            print(f"  Procesos analizados: {len(process_ids)}")
            print(f"  Soluciones construidas: {len(solutions_to_upload)}")
            print(f"  Soluciones indexadas: {succeeded}")
            print(f"  Fallos: {failed}")
            
            if failed > 0:
                print("\n  Soluciones con errores:")
                for r in result:
                    if not r.succeeded:
                        print(f"    - {r.key}: {r.error_message}")
            
            print()
            print("=" * 80)
            print(f"[OK] Construccion de soluciones completada!")
            print("=" * 80)
        
        else:
            print("[!] No se construyeron soluciones para indexar")
    
    except Exception as e:
        print(f"\n[X] Error durante la construccion: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await target_client.close()
        await openai_client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Construir soluciones globales consolidadas desde coa-propuestas-dev"
    )
    
    parser.add_argument(
        "--max-processes",
        type=int,
        default=None,
        help="Máximo de procesos a procesar (None = todos)"
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Cantidad de chunks a recuperar por categoría (default: 5)"
    )
    
    args = parser.parse_args()
    
    asyncio.run(build_global_solutions(
        max_processes=args.max_processes,
        top_k_chunks=args.top_k
    ))
