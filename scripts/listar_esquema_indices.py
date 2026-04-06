"""
Script para listar todos los índices de Azure Search y sus esquemas (columnas/campos).
"""
import os
from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient
from dotenv import load_dotenv

load_dotenv()

def listar_indices_y_esquemas():
    """Lista todos los índices y sus campos con propiedades."""
    
    search_endpoint = os.getenv('AZURE_SEARCH_ENDPOINT')
    search_key = os.getenv('AZURE_SEARCH_API_KEY')
    
    # Intentar también con KEY si API_KEY no existe
    if not search_key:
        search_key = os.getenv('AZURE_SEARCH_KEY')
    
    if not search_endpoint or not search_key:
        print("ERROR: Variables AZURE_SEARCH_ENDPOINT y AZURE_SEARCH_KEY deben estar en .env")
        return
    
    print(f"Conectando a: {search_endpoint}")
    print()
    
    client = SearchIndexClient(
        endpoint=search_endpoint,
        credential=AzureKeyCredential(search_key)
    )
    
    # Listar todos los índices
    indexes = list(client.list_indexes())
    
    print("=" * 100)
    print(f"TOTAL DE INDICES ENCONTRADOS: {len(indexes)}")
    print("=" * 100)
    print()
    
    for idx, index in enumerate(indexes, 1):
        print(f"[{idx}] INDICE: {index.name}")
        print(f"    Total de campos: {len(index.fields)}")
        print()
        print("    CAMPOS (COLUMNAS):")
        print("    " + "-" * 96)
        print(f"    {'NOMBRE DEL CAMPO':<35} {'TIPO':<20} {'PROPIEDADES':<40}")
        print("    " + "-" * 96)
        
        for field in index.fields:
            # Recopilar propiedades
            props = []
            if field.key:
                props.append("KEY")
            if field.searchable:
                props.append("Searchable")
            if field.filterable:
                props.append("Filterable")
            if field.sortable:
                props.append("Sortable")
            if field.facetable:
                props.append("Facetable")
            if hasattr(field, 'retrievable') and field.retrievable:
                props.append("Retrievable")
            
            props_str = ", ".join(props) if props else "-"
            
            print(f"    {field.name:<35} {str(field.type):<20} {props_str:<40}")
        
        print()
        print("=" * 100)
        print()

if __name__ == "__main__":
    listar_indices_y_esquemas()
