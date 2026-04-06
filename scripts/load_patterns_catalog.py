"""
Script para cargar patrones arquitectónicos al índice 'patterns-catalog'.

Lee patrones desde data/patterns_catalog.json, genera embeddings del
pattern_text y los sube a Azure AI Search.
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.aio import SearchClient
from openai import AsyncAzureOpenAI
import os

from scripts.azure_search_env import load_azure_search_from_env


async def generar_embedding(text: str, openai_client: AsyncAzureOpenAI, deployment: str) -> List[float]:
    """Genera embedding para un texto."""
    try:
        response = await openai_client.embeddings.create(
            input=text[:8000],  # Limitar tokens
            model=deployment
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"[X] Error generando embedding: {e}")
        return [0.0] * 1536  # Fallback


def construir_pattern_text(pattern: Dict[str, Any]) -> str:
    """
    Construye el texto completo del patrón para generar embedding.
    
    Incluye: nombre, descripción, capacidades y componentes recomendados.
    """
    parts = [
        f"Patrón: {pattern['pattern_name']}",
        f"\nDescripción: {pattern['description']}",
        f"\nCapacidades:",
    ]
    
    for cap in pattern['capabilities']:
        parts.append(f"- {cap}")
    
    parts.append("\nComponentes recomendados:")
    for comp in pattern['recommended_components']:
        parts.append(f"- {comp}")
    
    return "\n".join(parts)


async def cargar_patrones():
    """Carga patrones desde JSON y los indexa en Azure Search."""
    
    SEARCH_ENDPOINT, SEARCH_API_KEY = load_azure_search_from_env()
    INDEX_NAME = "patterns-catalog"
    
    OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    EMBEDDING_DEPLOYMENT = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME", "text-embedding-ada-002")
    
    PATTERNS_FILE = Path(__file__).parent.parent / "data" / "patterns_catalog.json"
    
    print("=" * 80)
    print("CARGANDO PATRONES ARQUITECTONICOS")
    print("=" * 80)
    print(f"[*] Archivo: {PATTERNS_FILE}")
    print(f"[*] Indice: {INDEX_NAME}")
    print(f"[*] Endpoint: {SEARCH_ENDPOINT}")
    print("=" * 80)
    print()
    
    # Verificar archivo
    if not PATTERNS_FILE.exists():
        print(f"[X] Error: No se encuentra el archivo {PATTERNS_FILE}")
        return 1
    
    # Cargar patrones
    with open(PATTERNS_FILE, 'r', encoding='utf-8') as f:
        patterns = json.load(f)
    
    print(f"[*] Total de patrones encontrados: {len(patterns)}")
    print()
    
    # Inicializar clientes
    openai_client = AsyncAzureOpenAI(
        api_key=OPENAI_API_KEY,
        api_version=OPENAI_API_VERSION,
        azure_endpoint=OPENAI_ENDPOINT,
    )
    
    credential = AzureKeyCredential(SEARCH_API_KEY)
    search_client = SearchClient(
        endpoint=SEARCH_ENDPOINT,
        index_name=INDEX_NAME,
        credential=credential
    )
    
    try:
        # Procesar cada patrón
        documents_to_upload = []
        
        for idx, pattern in enumerate(patterns, 1):
            pattern_id = pattern['pattern_id']
            pattern_name = pattern['pattern_name']
            
            print(f"[{idx}/{len(patterns)}] Procesando: {pattern_name}")
            
            # Construir pattern_text
            pattern_text = construir_pattern_text(pattern)
            
            # Generar embedding
            print(f"    [*] Generando embedding...")
            embedding = await generar_embedding(pattern_text, openai_client, EMBEDDING_DEPLOYMENT)
            
            # Convertir cloud_mapping a JSON string
            cloud_mapping_str = json.dumps(pattern['cloud_mapping'], ensure_ascii=False)
            
            # Crear documento para Azure Search
            document = {
                "pattern_id": pattern_id,
                "pattern_name": pattern_name,
                "description": pattern['description'],
                "capabilities": pattern['capabilities'],
                "recommended_components": pattern['recommended_components'],
                "cloud_mapping": cloud_mapping_str,
                "pattern_text": pattern_text,
                "pattern_vector": embedding
            }
            
            documents_to_upload.append(document)
            print(f"    [OK] Patron preparado")
        
        # Subir a Azure Search
        print()
        print("=" * 80)
        print(f"[*] Subiendo {len(documents_to_upload)} patrones a Azure Search...")
        print("=" * 80)
        
        result = await search_client.upload_documents(documents=documents_to_upload)
        
        # Contar éxitos y fallos
        succeeded = sum(1 for r in result if r.succeeded)
        failed = len(result) - succeeded
        
        print()
        print("=" * 80)
        print("[*] RESUMEN")
        print("=" * 80)
        print(f"  Patrones procesados: {len(patterns)}")
        print(f"  Patrones subidos exitosamente: {succeeded}")
        print(f"  Fallos: {failed}")
        print()
        
        if failed > 0:
            print("  Patrones con errores:")
            for r in result:
                if not r.succeeded:
                    print(f"    - {r.key}: {r.error_message}")
            print()
        
        print("=" * 80)
        print(f"[OK] Carga completada!")
        print(f"     Ver patrones en: {SEARCH_ENDPOINT}/indexes/{INDEX_NAME}")
        print("=" * 80)
        
        return 0 if failed == 0 else 1
    
    except Exception as e:
        print(f"\n[X] Error durante la carga: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    finally:
        await search_client.close()
        await openai_client.close()


if __name__ == "__main__":
    sys.exit(asyncio.run(cargar_patrones()))
