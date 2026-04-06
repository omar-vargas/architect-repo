"""Script para listar todos los proyectos indexados en Azure Search.

Agrupa por process_id y muestra cuántos chunks tiene cada proyecto.

Uso:
    python scripts\listar_proyectos_indexados.py
    python scripts\listar_proyectos_indexados.py --output proyectos.json
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Configuración del índice
INDEX_NAME = "coa-propuestas-dev"
SEARCH_ENDPOINT = os.getenv("INGESTION_SEARCH_ENDPOINT") or os.getenv("AZURE_SEARCH_ENDPOINT")
SEARCH_API_KEY = os.getenv("INGESTION_SEARCH_API_KEY") or os.getenv("AZURE_SEARCH_API_KEY")


def get_all_projects() -> Dict[str, Dict]:
    """Obtiene todos los proyectos únicos del índice."""
    
    if not SEARCH_ENDPOINT or not SEARCH_API_KEY:
        print("[ERROR] Configuracion de Azure Search no encontrada")
        print("[INFO] Asegurate de tener INGESTION_SEARCH_ENDPOINT y INGESTION_SEARCH_API_KEY en .env")
        sys.exit(1)
    
    print(f"[INFO] Conectando a Azure Search...")
    print(f"[INFO] Endpoint: {SEARCH_ENDPOINT}")
    print(f"[INFO] Indice: {INDEX_NAME}")
    print()
    
    # Crear cliente de búsqueda
    credential = AzureKeyCredential(SEARCH_API_KEY)
    search_client = SearchClient(
        endpoint=SEARCH_ENDPOINT,
        index_name=INDEX_NAME,
        credential=credential
    )
    
    # Obtener todos los documentos
    print("[INFO] Recuperando todos los documentos del indice...")
    
    projects = defaultdict(lambda: {
        "process_id": "",
        "chunks": [],
        "total_chunks": 0,
        "doc_types": set(),
        "doc_names": set()
    })
    
    # Buscar todos los documentos (búsqueda vacía = todos)
    results = search_client.search(
        search_text="*",
        select=["id", "process_id", "doc_id", "doc_name", "doc_type", "chunk_index", "chunk_total", "chunk_name"],
        top=10000  # Máximo permitido
    )
    
    total_chunks = 0
    
    for doc in results:
        process_id = doc.get("process_id", "unknown")
        
        if not process_id or process_id == "unknown":
            continue
        
        # Agregar información del chunk
        projects[process_id]["process_id"] = process_id
        projects[process_id]["chunks"].append({
            "id": doc.get("id"),
            "doc_id": doc.get("doc_id"),
            "doc_name": doc.get("doc_name"),
            "doc_type": doc.get("doc_type"),
            "chunk_index": doc.get("chunk_index"),
            "chunk_total": doc.get("chunk_total"),
            "chunk_name": doc.get("chunk_name")
        })
        
        # Agregar doc_type y doc_name únicos
        if doc.get("doc_type"):
            projects[process_id]["doc_types"].add(doc.get("doc_type"))
        if doc.get("doc_name"):
            projects[process_id]["doc_names"].add(doc.get("doc_name"))
        
        total_chunks += 1
    
    print(f"[OK] Total de chunks recuperados: {total_chunks}")
    print(f"[OK] Total de proyectos unicos (process_id): {len(projects)}")
    print()
    
    # Calcular totales y convertir sets a listas
    for project_id, project_data in projects.items():
        project_data["total_chunks"] = len(project_data["chunks"])
        project_data["doc_types"] = sorted(list(project_data["doc_types"]))
        project_data["doc_names"] = sorted(list(project_data["doc_names"]))
    
    return dict(projects)


def format_summary(projects: Dict[str, Dict]) -> Dict:
    """Formatea un resumen de los proyectos."""
    
    summary = {
        "metadata": {
            "index_name": INDEX_NAME,
            "total_projects": len(projects),
            "total_chunks": sum(p["total_chunks"] for p in projects.values())
        },
        "projects": []
    }
    
    # Ordenar por process_id
    for process_id in sorted(projects.keys()):
        project_data = projects[process_id]
        
        summary["projects"].append({
            "process_id": process_id,
            "total_chunks": project_data["total_chunks"],
            "doc_types": project_data["doc_types"],
            "total_doc_types": len(project_data["doc_types"]),
            "doc_names": project_data["doc_names"],
            "total_documents": len(project_data["doc_names"])
        })
    
    return summary


def format_detailed(projects: Dict[str, Dict]) -> Dict:
    """Formatea información detallada de los proyectos."""
    
    detailed = {
        "metadata": {
            "index_name": INDEX_NAME,
            "total_projects": len(projects),
            "total_chunks": sum(p["total_chunks"] for p in projects.values())
        },
        "projects": []
    }
    
    # Ordenar por process_id
    for process_id in sorted(projects.keys()):
        project_data = projects[process_id]
        
        detailed["projects"].append({
            "process_id": process_id,
            "total_chunks": project_data["total_chunks"],
            "doc_types": project_data["doc_types"],
            "total_doc_types": len(project_data["doc_types"]),
            "doc_names": project_data["doc_names"],
            "total_documents": len(project_data["doc_names"]),
            "chunks": project_data["chunks"]
        })
    
    return detailed


def print_summary(projects: Dict[str, Dict]):
    """Imprime un resumen en consola."""
    
    total_chunks = sum(p["total_chunks"] for p in projects.values())
    
    print("=" * 80)
    print("PROYECTOS INDEXADOS EN AZURE SEARCH")
    print("=" * 80)
    print()
    print(f"INDICE: {INDEX_NAME}")
    print(f"TOTAL DE PROYECTOS: {len(projects)}")
    print(f"TOTAL DE CHUNKS: {total_chunks}")
    print()
    print("=" * 80)
    print(f"{'PROCESS_ID':<40} {'CHUNKS':<10} {'DOCS':<10} {'TIPOS'}")
    print("=" * 80)
    
    for process_id in sorted(projects.keys()):
        project_data = projects[process_id]
        
        print(
            f"{process_id:<40} "
            f"{project_data['total_chunks']:<10} "
            f"{len(project_data['doc_names']):<10} "
            f"{', '.join(project_data['doc_types'][:3])}"
        )
    
    print("=" * 80)


def main():
    parser = argparse.ArgumentParser(
        description="Listar todos los proyectos indexados en Azure Search"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Archivo JSON de salida (ej: proyectos.json)"
    )
    
    parser.add_argument(
        "--detailed",
        "-d",
        action="store_true",
        help="Incluir informacion detallada de cada chunk"
    )
    
    parser.add_argument(
        "--pretty",
        "-p",
        action="store_true",
        help="Formato JSON con indentacion"
    )
    
    args = parser.parse_args()
    
    # Obtener proyectos
    projects = get_all_projects()
    
    # Imprimir resumen en consola
    print_summary(projects)
    print()
    
    # Generar JSON
    if args.detailed:
        json_data = format_detailed(projects)
    else:
        json_data = format_summary(projects)
    
    # Guardar o imprimir
    if args.output:
        output_path = Path(args.output)
        
        with open(output_path, "w", encoding="utf-8") as f:
            if args.pretty:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            else:
                json.dump(json_data, f, ensure_ascii=False)
        
        print(f"[OK] JSON guardado en: {output_path}")
        print(f"[INFO] Tamaño: {output_path.stat().st_size / 1024:.2f} KB")
    else:
        # Imprimir JSON en consola
        if args.pretty:
            print(json.dumps(json_data, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(json_data, ensure_ascii=False))


if __name__ == "__main__":
    main()
