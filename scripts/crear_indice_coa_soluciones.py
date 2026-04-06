"""
Script para crear el índice 'coa-soluciones-dev' en Azure AI Search.

Este índice almacena soluciones consolidadas por process_id, construidas
a partir de los chunks documentales del índice coa-propuestas-dev.
"""

import sys
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex,
    SearchField,
    SearchFieldDataType,
    SimpleField,
    SearchableField,
    VectorSearch,
    HnswAlgorithmConfiguration,
    VectorSearchProfile,
)

from scripts.azure_search_env import load_azure_search_from_env


def crear_indice_coa_soluciones(force_recreate: bool = False):
    """Crea el índice coa-soluciones-dev en Azure AI Search."""

    SEARCH_ENDPOINT, SEARCH_API_KEY = load_azure_search_from_env()
    INDEX_NAME = "coa-soluciones-dev"
    
    print("=" * 80)
    print("CREANDO INDICE: coa-soluciones-dev")
    print("=" * 80)
    print(f"Endpoint: {SEARCH_ENDPOINT}")
    print(f"Indice: {INDEX_NAME}")
    print()
    
    # Cliente
    credential = AzureKeyCredential(SEARCH_API_KEY)
    index_client = SearchIndexClient(endpoint=SEARCH_ENDPOINT, credential=credential)
    
    # Definir campos del índice de soluciones consolidadas
    fields = [
        SimpleField(
            name="solution_id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True
        ),
        SearchableField(
            name="process_id",
            type=SearchFieldDataType.String,
            filterable=True,
            sortable=True
        ),
        SearchField(
            name="capabilities",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            searchable=True,
            filterable=True,
            facetable=True
        ),
        SearchField(
            name="pattern_ids",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            searchable=True,
            filterable=True,
            facetable=True
        ),
        SearchableField(
            name="canonical_architecture_json",
            type=SearchFieldDataType.String,
            filterable=False
        ),
        SearchableField(
            name="summary_text",
            type=SearchFieldDataType.String
        ),
        SearchField(
            name="source_refs",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            searchable=True
        ),
        SearchField(
            name="doc_types_included",
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            filterable=True,
            facetable=True
        ),
        SimpleField(
            name="total_chunks_processed",
            type=SearchFieldDataType.Int32,
            filterable=True,
            sortable=True
        ),
        SimpleField(
            name="created_at",
            type=SearchFieldDataType.String,
            filterable=True,
            sortable=True
        ),
        SearchField(
            name="solution_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=1536,
            vector_search_profile_name="vector-profile"
        ),
    ]
    
    # Configuración de búsqueda vectorial
    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(name="hnsw-config")
        ],
        profiles=[
            VectorSearchProfile(
                name="vector-profile",
                algorithm_configuration_name="hnsw-config"
            )
        ]
    )
    
    # Crear índice
    index = SearchIndex(
        name=INDEX_NAME,
        fields=fields,
        vector_search=vector_search
    )
    
    try:
        # Verificar si ya existe
        try:
            existing_index = index_client.get_index(INDEX_NAME)
            print(f"[!] El indice '{INDEX_NAME}' ya existe.")
            print(f"    Campos: {len(existing_index.fields)}")
            print()
            
            if force_recreate:
                print(f"[*] Forzando recreacion (--force)...")
                index_client.delete_index(INDEX_NAME)
                print(f"[OK] Indice '{INDEX_NAME}' eliminado")
            else:
                print("[*] El indice ya existe. Usa --force para recrearlo.")
                print(f"    Comando: python {Path(__file__).name} --force")
                return
        except Exception:
            pass  # No existe, continuar con creación
        
        # Crear índice
        result = index_client.create_index(index)
        
        print("=" * 80)
        print(f"[OK] INDICE CREADO EXITOSAMENTE: {result.name}")
        print("=" * 80)
        print(f"Total de campos: {len(result.fields)}")
        print()
        print("Campos creados:")
        for field in result.fields:
            field_type = str(field.type)
            print(f"  - {field.name:35} {field_type}")
        print()
        print("=" * 80)
        print(f"[OK] Listo para consolidar soluciones!")
        print("=" * 80)
        
    except Exception as e:
        print(f"[X] Error creando indice: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crear índice coa-soluciones-dev en Azure AI Search")
    parser.add_argument("--force", action="store_true", help="Forzar recreación si el índice ya existe")
    args = parser.parse_args()
    
    crear_indice_coa_soluciones(force_recreate=args.force)
