"""Script de indexación masiva de documentos con clasificación automática usando LLM.

Este script procesa archivos Word, PDF y Excel de la carpeta EstimacionPpta/,
extrae texto, clasifica el doc_type usando un LLM, genera embeddings e indexa.
"""

import asyncio
import sys
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.aio import SearchClient
from openai import AsyncAzureOpenAI
from src.config.settings import load_settings

# Librerías para extracción de texto
try:
    import pypdf
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False
    print("[!] pypdf no disponible. Instala con: pip install pypdf")

try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("[!] python-docx no disponible. Instala con: pip install python-docx")

try:
    import openpyxl
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    print("[!] openpyxl no disponible. Instala con: pip install openpyxl")


# MAPEO DE DOC_TYPES VÁLIDOS
DOC_TYPES_VALIDOS = [
    "propuesta_tecnica",
    "propuesta_comercial", 
    "estimacion_esfuerzo",
    "arquitectura_solucion",
    "presentacion",
    "hoja_vida",
    "formulario_tecnico",
    "documento_insumo",
    "documento_tecnico",
    "informe_tecnico",
    "minuta_contrato",
    "acta",
    "comunicacion",
    "otro"
]


def extraer_texto_pdf(file_path: Path) -> Optional[str]:
    """Extrae texto de un archivo PDF."""
    if not PYPDF_AVAILABLE:
        return None
    
    try:
        text = []
        with open(file_path, 'rb') as f:
            reader = pypdf.PdfReader(f)
            for page in reader.pages[:10]:  # Primeras 10 páginas
                text.append(page.extract_text())
        
        resultado = '\n'.join(text)
        return resultado if len(resultado) > 50 else None
    except Exception as e:
        print(f"[X] Error leyendo PDF {file_path.name}: {e}")
        return None


def extraer_texto_docx(file_path: Path) -> Optional[str]:
    """Extrae texto de un archivo Word."""
    if not DOCX_AVAILABLE:
        return None
    
    try:
        doc = docx.Document(file_path)
        text = []
        for para in doc.paragraphs[:100]:  # Primeros 100 párrafos
            if para.text.strip():
                text.append(para.text.strip())
        
        resultado = '\n'.join(text)
        return resultado if len(resultado) > 50 else None
    except Exception as e:
        print(f"[X] Error leyendo DOCX {file_path.name}: {e}")
        return None


def extraer_texto_excel(file_path: Path) -> Optional[str]:
    """Extrae texto de un archivo Excel."""
    if not OPENPYXL_AVAILABLE:
        return None
    
    try:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        text = []
        
        # Extraer de las primeras 3 hojas
        for sheet_name in wb.sheetnames[:3]:
            ws = wb[sheet_name]
            text.append(f"=== HOJA: {sheet_name} ===")
            
            # Primeras 50 filas
            for row in ws.iter_rows(max_row=50, values_only=True):
                row_text = ' | '.join([str(cell) for cell in row if cell is not None])
                if row_text.strip():
                    text.append(row_text)
        
        wb.close()
        resultado = '\n'.join(text)
        return resultado if len(resultado) > 50 else None
    except Exception as e:
        print(f"[X] Error leyendo Excel {file_path.name}: {e}")
        return None


def extraer_texto(file_path: Path) -> Optional[str]:
    """Extrae texto según la extensión del archivo."""
    ext = file_path.suffix.lower()
    
    if ext == '.pdf':
        return extraer_texto_pdf(file_path)
    elif ext in ['.docx', '.doc']:
        return extraer_texto_docx(file_path)
    elif ext in ['.xlsx', '.xls']:
        return extraer_texto_excel(file_path)
    else:
        return None


async def clasificar_doc_type_con_llm(
    filename: str,
    contenido: str,
    openai_client: AsyncAzureOpenAI,
    llm_deployment: str
) -> Tuple[str, str]:
    """
    Clasifica el doc_type usando un LLM.
    
    Returns:
        (doc_type, rationale)
    """
    
    # Limitar contenido a ~2000 caracteres
    contenido_preview = contenido[:2000]
    
    system_prompt = f"""Eres un experto clasificador de documentos de proyectos de software y consultoría.

Tu tarea es clasificar el tipo de documento basándote en:
1. El nombre del archivo
2. El contenido del documento

CATEGORÍAS VÁLIDAS (doc_type):
{json.dumps(DOC_TYPES_VALIDOS, indent=2)}

DEFINICIONES:
- propuesta_tecnica: Propuestas técnicas de solución, alcance, arquitectura
- propuesta_comercial: Propuestas de precio, cotizaciones
- estimacion_esfuerzo: Estimaciones de esfuerzo, horas, recursos (Excel)
- arquitectura_solucion: Diagramas, diseños de arquitectura
- presentacion: Presentaciones (PowerPoint)
- hoja_vida: CV, hojas de vida de consultores
- formulario_tecnico: Formularios de información técnica
- documento_insumo: Documentos de soporte, hallazgos, mejoras
- documento_tecnico: Documentación técnica general
- informe_tecnico: Informes de proyecto, avances
- minuta_contrato: Minutas de contratos
- acta: Actas de reunión
- comunicacion: Comunicaciones oficiales
- otro: Otros documentos no clasificables

RESPONDE SOLO CON UN JSON:
{{
  "doc_type": "tipo_clasificado",
  "rationale": "breve explicación de por qué (max 100 caracteres)"
}}"""

    user_prompt = f"""Clasifica este documento:

NOMBRE DEL ARCHIVO:
{filename}

CONTENIDO (preview):
{contenido_preview}

Responde SOLO con JSON, sin markdown."""

    try:
        response = await openai_client.chat.completions.create(
            model=llm_deployment,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.1,
            max_tokens=200
        )
        
        raw_response = response.choices[0].message.content.strip()
        
        # Limpiar markdown si existe
        if raw_response.startswith("```"):
            lines = raw_response.split('\n')
            raw_response = '\n'.join([l for l in lines if not l.startswith("```")])
        
        # Parsear JSON
        result = json.loads(raw_response)
        
        doc_type = result.get("doc_type", "otro")
        rationale = result.get("rationale", "clasificación automática")
        
        # Validar que sea un doc_type válido
        if doc_type not in DOC_TYPES_VALIDOS:
            doc_type = "otro"
        
        return doc_type, rationale
        
    except Exception as e:
        print(f"[X] Error clasificando con LLM: {e}")
        return "otro", f"error: {str(e)[:50]}"


def crear_chunks(texto: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
    """Divide el texto en chunks con overlap."""
    palabras = texto.split()
    chunks = []
    
    i = 0
    while i < len(palabras):
        chunk = ' '.join(palabras[i:i+chunk_size])
        chunks.append(chunk)
        i += (chunk_size - overlap)
    
    return chunks if chunks else [texto]


async def generar_embedding(texto: str, openai_client: AsyncAzureOpenAI, deployment: str) -> List[float]:
    """Genera embedding para un texto."""
    try:
        response = await openai_client.embeddings.create(
            input=texto[:8000],  # Limitar tokens
            model=deployment
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"[X] Error generando embedding: {e}")
        return [0.0] * 1536  # Fallback


def crear_chunk_id(process_id: str, doc_id: str, chunk_index: int) -> str:
    """Crea ID único para el chunk con timestamp para evitar sobrescrituras."""
    import uuid
    # Usar UUID aleatorio en lugar de hash determinístico
    # Esto permite indexar el mismo archivo múltiples veces sin sobrescribir
    unique_id = str(uuid.uuid4())[:8]
    raw = f"{process_id}_{doc_id}_{chunk_index}_{unique_id}"
    return hashlib.md5(raw.encode()).hexdigest()


async def procesar_archivo(
    archivo: Path,
    process_id: str,
    openai_client: AsyncAzureOpenAI,
    llm_deployment: str,
    embedding_deployment: str,
    max_chunks: int = 5
) -> List[Dict]:
    """
    Procesa un archivo completo: extrae texto, clasifica, chunking, embeddings.
    
    Returns:
        Lista de documentos listos para indexar
    """
    
    # 1. Extraer texto
    texto = extraer_texto(archivo)
    if not texto:
        return []
    
    # 2. Clasificar doc_type con LLM
    doc_type, rationale = await clasificar_doc_type_con_llm(
        archivo.name,
        texto,
        openai_client,
        llm_deployment
    )
    
    # Limpiar nombre de archivo para PowerShell
    archivo_display = archivo.name[:40].encode('ascii', errors='replace').decode('ascii')
    rationale_display = rationale[:30].encode('ascii', errors='replace').decode('ascii')
    print(f"  [+] {archivo_display:40s} -> {doc_type:25s} ({rationale_display})")
    
    # 3. Crear chunks
    chunks_texto = crear_chunks(texto, chunk_size=1000, overlap=100)
    chunks_texto = chunks_texto[:max_chunks]  # Limitar chunks por archivo
    
    # 4. Generar embeddings y crear documentos
    documentos = []
    doc_id = archivo.stem
    
    for idx, chunk_texto in enumerate(chunks_texto):
        # Generar embedding
        embedding = await generar_embedding(chunk_texto, openai_client, embedding_deployment)
        
        # Crear documento
        chunk_id = crear_chunk_id(process_id, doc_id, idx)
        
        documento = {
            "id": chunk_id,
            "process_id": process_id,
            "doc_id": doc_id,
            "doc_name": archivo.name,
            "doc_type": doc_type,
            "chunk_index": idx,
            "chunk_total": len(chunks_texto),
            "chunk_name": f"{doc_type}_chunk_{idx}",
            "chunk_text": chunk_texto[:4000],  # Limitar tamaño
            "chunk_vector": embedding,
            "utility_class": "must_have" if doc_type in ["propuesta_tecnica", "estimacion_esfuerzo", "arquitectura_solucion"] else "nice_to_have",
            "chunk_tokens": len(chunk_texto.split()),
            "chunk_size_target": 1000,
            "overlap_target": 100,
            "source_path": str(archivo),
        }
        
        documentos.append(documento)
    
    return documentos


async def indexar_carpeta_masivo(
    carpeta_path: str,
    index_name: str = "global-propuestas-soluciones",
    max_archivos: int = 50,
    max_chunks_por_archivo: int = 5,
    extensiones: List[str] = [".pdf", ".docx", ".xlsx"],
    skip_archivos: int = 0
):
    """
    Indexa documentos de una carpeta masivamente con clasificación automática.
    """
    
    settings = load_settings()
    openai_settings = settings.azure_openai
    search_settings = settings.azure_search
    
    # Clientes
    openai_client = AsyncAzureOpenAI(
        api_key=openai_settings.api_key,
        api_version=openai_settings.api_version,
        azure_endpoint=openai_settings.endpoint,
    )
    
    credential = AzureKeyCredential(search_settings.api_key)
    search_client = SearchClient(
        endpoint=search_settings.endpoint,
        index_name=index_name,
        credential=credential
    )
    
    carpeta = Path(carpeta_path)
    
    print(f"[*] INDEXACION MASIVA CON CLASIFICACION AUTOMATICA (LLM)")
    print(f"=" * 80)
    print(f"[*] Carpeta: {carpeta}")
    print(f"[*] Indice: {index_name}")
    print(f"[*] Max archivos: {max_archivos}")
    print(f"[*] Skip archivos: {skip_archivos}")
    print(f"[*] Max chunks/archivo: {max_chunks_por_archivo}")
    print(f"[*] Extensiones: {', '.join(extensiones)}")
    print(f"=" * 80)
    
    # Verificar librerías
    if not PYPDF_AVAILABLE:
        print("[!] ADVERTENCIA: pypdf no disponible, no se procesaran PDFs")
    if not DOCX_AVAILABLE:
        print("[!] ADVERTENCIA: python-docx no disponible, no se procesaran Word")
    if not OPENPYXL_AVAILABLE:
        print("[!] ADVERTENCIA: openpyxl no disponible, no se procesaran Excel")
    
    documentos_a_indexar = []
    archivos_procesados = 0
    archivos_saltados = 0  # Counter para skip
    archivos_por_doc_type = {}
    errores = []
    
    try:
        # Recorrer subcarpetas (cada una es un proceso)
        for proceso_folder in sorted(carpeta.iterdir()):
            if not proceso_folder.is_dir():
                continue
            
            process_id = proceso_folder.name
            print(f"\n[>] Proceso: {process_id}")
            
            # Recorrer archivos del proceso
            for archivo in proceso_folder.rglob("*"):
                if not archivo.is_file():
                    continue
                
                if archivo.suffix.lower() not in extensiones:
                    continue
                
                if archivos_procesados >= max_archivos:
                    print(f"\n[!] Limite de {max_archivos} archivos alcanzado")
                    break
                
                # Saltar archivos si se especificó skip
                if archivos_saltados < skip_archivos:
                    archivos_saltados += 1
                    continue
                
                try:
                    # Procesar archivo
                    documentos = await procesar_archivo(
                        archivo,
                        process_id,
                        openai_client,
                        openai_settings.deployment_name,
                        openai_settings.embedding_deployment_name,
                        max_chunks_por_archivo
                    )
                    
                    if documentos:
                        documentos_a_indexar.extend(documentos)
                        archivos_procesados += 1
                        
                        # Contar por doc_type
                        doc_type = documentos[0]["doc_type"]
                        archivos_por_doc_type[doc_type] = archivos_por_doc_type.get(doc_type, 0) + 1
                    
                except Exception as e:
                    archivo_display = archivo.name.encode('ascii', errors='replace').decode('ascii')
                    error_display = str(e).encode('ascii', errors='replace').decode('ascii')
                    errores.append((archivo_display, error_display))
                    print(f"  [X] Error procesando {archivo_display}: {error_display}")
            
            if archivos_procesados >= max_archivos:
                break
        
        # Indexar en lotes
        if documentos_a_indexar:
            print(f"\n{'='*80}")
            print(f"[*] Indexando {len(documentos_a_indexar)} chunks de {archivos_procesados} archivos...")
            print(f"{'='*80}")
            
            batch_size = 50
            for i in range(0, len(documentos_a_indexar), batch_size):
                batch = documentos_a_indexar[i:i+batch_size]
                
                try:
                    await search_client.upload_documents(documents=batch)
                    print(f"  [OK] Lote {i//batch_size + 1}: {len(batch)} chunks indexados")
                except Exception as e:
                    print(f"  [X] Error en lote {i//batch_size + 1}: {e}")
                    
                    # Si es error de storage, detener
                    if "quota" in str(e).lower() or "storage" in str(e).lower():
                        print(f"\n[!!] ERROR DE CAPACIDAD: Storage lleno")
                        print(f"     Indexados {i} chunks antes del error")
                        break
        
        # Resumen final
        print(f"\n{'='*80}")
        print(f"[*] RESUMEN FINAL")
        print(f"{'='*80}")
        print(f"  Archivos procesados: {archivos_procesados}")
        print(f"  Chunks generados: {len(documentos_a_indexar)}")
        print(f"  Errores: {len(errores)}")
        
        if archivos_por_doc_type:
            print(f"\n  Distribucion por doc_type:")
            for doc_type, count in sorted(archivos_por_doc_type.items(), key=lambda x: -x[1]):
                print(f"    - {doc_type:30s}: {count:3d} archivos")
        
        if errores:
            print(f"\n  Archivos con errores:")
            for filename, error in errores[:10]:  # Primeros 10
                print(f"    - {filename[:50]:50s}: {error[:50]}")
        
        print(f"\n{'='*80}")
        print(f"[OK] Indexacion completada!")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n[X] Error durante indexacion masiva: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await search_client.close()
        await openai_client.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Indexa documentos masivamente con clasificacion automatica usando LLM"
    )
    
    parser.add_argument(
        "--carpeta",
        default=r"C:\Users\omar.vargas\Documents\Global_mvm\tool-estimacion\EstimacionPpta",
        help="Path a carpeta EstimacionPpta"
    )
    parser.add_argument(
        "--index",
        default="global-propuestas-soluciones",
        help="Nombre del indice de destino"
    )
    parser.add_argument(
        "--max-archivos",
        type=int,
        default=50,
        help="Maximo de archivos a procesar"
    )
    parser.add_argument(
        "--max-chunks",
        type=int,
        default=5,
        help="Maximo de chunks por archivo"
    )
    parser.add_argument(
        "--skip-archivos",
        type=int,
        default=0,
        help="Numero de archivos a saltar al inicio (para continuar indexacion)"
    )
    parser.add_argument(
        "--extensiones",
        nargs="+",
        default=[".pdf", ".docx", ".xlsx"],
        help="Extensiones a procesar (default: .pdf .docx .xlsx)"
    )
    
    args = parser.parse_args()
    
    print("\n[*] INDEXADOR MASIVO CON CLASIFICACION AUTOMATICA")
    print("=" * 80)
    
    asyncio.run(indexar_carpeta_masivo(
        carpeta_path=args.carpeta,
        index_name=args.index,
        max_archivos=args.max_archivos,
        max_chunks_por_archivo=args.max_chunks,
        extensiones=args.extensiones,
        skip_archivos=args.skip_archivos
    ))
