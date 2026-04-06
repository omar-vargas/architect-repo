"""Script para crear un nuevo índice en Azure Search con el mismo schema que epm-contratos.

Este script crea el índice 'global-propuestas-soluciones' para almacenar
documentos de propuestas técnicas, comerciales y estimaciones de Global MVM.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes.aio import SearchIndexClient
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
from src.config.settings import load_settings


async def crear_indice_global_propuestas(index_name: str = "global-propuestas-soluciones"):
    """
    Crea un nuevo índice en Azure Search con el mismo schema que epm-contratos.
    
    Args:
        index_name: Nombre del nuevo índice (default: 'global-propuestas-soluciones')
    """
    
    settings = load_settings()
    search_settings = settings.azure_search
    
    # Cliente para gestión de índices
    credential = AzureKeyCredential(search_settings.api_key)
    index_client = SearchIndexClient(
        endpoint=search_settings.endpoint,
        credential=credential
    )
    
    print(f"[*] Creando indice: {index_name}")
    print(f"[*] Endpoint: {search_settings.endpoint}")
    print("=" * 80)
    
    try:
        # Verificar si el índice ya existe
        print(f"\n[*] Verificando si el indice '{index_name}' ya existe...")
        
        try:
            existing_index = await index_client.get_index(index_name)
            print(f"[!] El indice '{index_name}' YA EXISTE.")
            print(f"    Creado en: {existing_index.e_tag if hasattr(existing_index, 'e_tag') else 'N/A'}")
            
            respuesta = input("\n    Deseas ELIMINARLO y recrearlo? (SI/NO): ")
            if respuesta.upper() == "SI":
                print(f"\n[X] Eliminando indice existente...")
                await index_client.delete_index(index_name)
                print(f"[OK] Indice eliminado.")
            else:
                print(f"\n[i] Operacion cancelada. Manteniendo indice existente.")
                await index_client.close()
                return
        except Exception:
            # El índice no existe, continuar con creación
            print(f"[OK] El indice no existe, procediendo con creacion...")
        
        # Definir campos del índice (MISMO SCHEMA que epm-contratos)
        fields = [
            # Campo clave
            SimpleField(
                name="id",
                type=SearchFieldDataType.String,
                key=True,
                filterable=True,
            ),
            
            # Metadatos del documento
            SearchableField(
                name="process_id",
                type=SearchFieldDataType.String,
                filterable=True,
                sortable=True,
            ),
            SearchableField(
                name="doc_id",
                type=SearchFieldDataType.String,
                filterable=True,
                sortable=True,
            ),
            SearchableField(
                name="doc_name",
                type=SearchFieldDataType.String,
                filterable=True,
            ),
            SearchableField(
                name="doc_type",
                type=SearchFieldDataType.String,
                filterable=True,
                facetable=True,
            ),
            
            # Metadatos del chunk
            SimpleField(
                name="chunk_index",
                type=SearchFieldDataType.Int32,
                filterable=True,
                sortable=True,
            ),
            SimpleField(
                name="chunk_total",
                type=SearchFieldDataType.Int32,
                filterable=True,
            ),
            SearchableField(
                name="chunk_name",
                type=SearchFieldDataType.String,
                filterable=False,
            ),
            
            # Contenido del chunk (searchable)
            SearchableField(
                name="chunk_text",
                type=SearchFieldDataType.String,
                analyzer_name="es.microsoft",  # Español
            ),
            
            # Clasificación de utilidad
            SearchableField(
                name="utility_class",
                type=SearchFieldDataType.String,
                filterable=True,
                facetable=True,
            ),
            
            # Metadatos técnicos
            SimpleField(
                name="chunk_tokens",
                type=SearchFieldDataType.Int32,
                filterable=True,
            ),
            SimpleField(
                name="chunk_size_target",
                type=SearchFieldDataType.Int32,
                filterable=False,
            ),
            SimpleField(
                name="overlap_target",
                type=SearchFieldDataType.Int32,
                filterable=False,
            ),
            SearchableField(
                name="source_path",
                type=SearchFieldDataType.String,
                filterable=False,
            ),
            
            # Vector embedding (1536 dimensiones para text-embedding-ada-002)
            SearchField(
                name="chunk_vector",
                type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True,
                vector_search_dimensions=1536,
                vector_search_profile_name="vector-profile-hnsw",
            ),
        ]
        
        # Configuración de búsqueda vectorial (HNSW)
        vector_search = VectorSearch(
            algorithms=[
                HnswAlgorithmConfiguration(
                    name="hnsw-config",
                    parameters={
                        "m": 4,
                        "efConstruction": 400,
                        "efSearch": 500,
                        "metric": "cosine"
                    }
                )
            ],
            profiles=[
                VectorSearchProfile(
                    name="vector-profile-hnsw",
                    algorithm_configuration_name="hnsw-config",
                )
            ],
        )
        
        # Crear el índice
        index = SearchIndex(
            name=index_name,
            fields=fields,
            vector_search=vector_search,
        )
        
        print(f"\n[*] Creando indice en Azure Search...")
        result = await index_client.create_index(index)
        
        print(f"\n{'='*80}")
        print(f"[OK] INDICE CREADO EXITOSAMENTE!")
        print(f"{'='*80}")
        print(f"  Nombre: {result.name}")
        print(f"  Campos: {len(result.fields)}")
        print(f"  Vector search: Habilitado (HNSW, 1536 dims)")
        print(f"  Analizador: es.microsoft (Español)")
        print(f"\n  Campos principales:")
        for field in result.fields[:10]:  # Primeros 10
            print(f"    - {field.name:20s} ({field.type})")
        
        print(f"\n{'='*80}")
        print(f"[>] SIGUIENTES PASOS:")
        print(f"  1. Verificar Free Tier: python scripts/verificar_capacidad_azure.py")
        print(f"  2. Indexar documentos: python scripts/indexar_propuestas.py --index {index_name}")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n[X] Error al crear indice: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await index_client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Crea un nuevo indice en Azure Search para propuestas y soluciones"
    )
    
    parser.add_argument(
        "--index-name",
        default="global-propuestas-soluciones",
        help="Nombre del nuevo indice (default: global-propuestas-soluciones)"
    )
    
    args = parser.parse_args()
    
    print("\n[*] CREADOR DE INDICE AZURE SEARCH")
    print("=" * 80)
    
    asyncio.run(crear_indice_global_propuestas(args.index_name))
