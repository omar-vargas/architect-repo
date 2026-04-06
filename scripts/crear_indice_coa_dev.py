"""
Script para crear el índice en Azure AI Search con el esquema requerido.

Crea el índice 'coa-propuestas-dev' con todos los campos necesarios
para almacenar documentos chunked con embeddings vectoriales.
"""

import sys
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


def crear_indice_coa_propuestas_dev():
    """Crea el índice coa-propuestas-dev en Azure AI Search."""

    SEARCH_ENDPOINT, SEARCH_API_KEY = load_azure_search_from_env()
    INDEX_NAME = "coa-propuestas-dev"
    
    print("=" * 80)
    print("CREANDO INDICE EN AZURE AI SEARCH")
    print("=" * 80)
    print(f"Endpoint: {SEARCH_ENDPOINT}")
    print(f"Indice: {INDEX_NAME}")
    print()
    
    # Cliente
    credential = AzureKeyCredential(SEARCH_API_KEY)
    index_client = SearchIndexClient(endpoint=SEARCH_ENDPOINT, credential=credential)
    
    # Definir campos (EXACTAMENTE como global-propuestas-soluciones)
    fields = [
        SimpleField(
            name="id",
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
        SearchableField(
            name="doc_id",
            type=SearchFieldDataType.String,
            filterable=True,
            sortable=True
        ),
        SearchableField(
            name="doc_name",
            type=SearchFieldDataType.String,
            filterable=True
        ),
        SearchableField(
            name="doc_type",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True
        ),
        SimpleField(
            name="chunk_index",
            type=SearchFieldDataType.Int32,
            filterable=True,
            sortable=True
        ),
        SimpleField(
            name="chunk_total",
            type=SearchFieldDataType.Int32,
            filterable=True
        ),
        SearchableField(
            name="chunk_name",
            type=SearchFieldDataType.String
        ),
        SearchableField(
            name="chunk_text",
            type=SearchFieldDataType.String
        ),
        SearchableField(
            name="utility_class",
            type=SearchFieldDataType.String,
            filterable=True,
            facetable=True
        ),
        SimpleField(
            name="chunk_tokens",
            type=SearchFieldDataType.Int32,
            filterable=True
        ),
        SimpleField(
            name="chunk_size_target",
            type=SearchFieldDataType.Int32
        ),
        SimpleField(
            name="overlap_target",
            type=SearchFieldDataType.Int32
        ),
        SearchableField(
            name="source_path",
            type=SearchFieldDataType.String
        ),
        SearchField(
            name="chunk_vector",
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
            
            respuesta = input("¿Deseas ELIMINAR y RECREAR el indice? (si/no): ").lower()
            if respuesta == "si":
                index_client.delete_index(INDEX_NAME)
                print(f"[OK] Indice '{INDEX_NAME}' eliminado")
            else:
                print("[*] Operacion cancelada")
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
            print(f"  - {field.name:30} {field.type}")
        print()
        print("=" * 80)
        print(f"[OK] Listo para indexar documentos!")
        print("=" * 80)
        
    except Exception as e:
        print(f"[X] Error creando indice: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    crear_indice_coa_propuestas_dev()
