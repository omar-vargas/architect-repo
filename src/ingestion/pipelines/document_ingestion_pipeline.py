"""
Pipeline completo de ingestión de documentos a Azure AI Search.

Orquesta todo el flujo: extracción -> clasificación -> chunking -> embeddings -> indexación.
"""

import hashlib
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional

from azure.core.credentials import AzureKeyCredential
from azure.search.documents.aio import SearchClient
from openai import AsyncAzureOpenAI

from src.ingestion.config.doc_types import get_utility_class
from src.ingestion.config.ingestion_config import IngestionConfig
from src.ingestion.extractors.extractor_factory import ExtractorFactory
from src.ingestion.classifiers.llm_classifier import LLMClassifier
from src.ingestion.chunkers.overlap_chunker import OverlapChunker
from src.ingestion.pipelines.base_pipeline import BasePipeline, PipelineResult


class DocumentIngestionPipeline(BasePipeline):
    """
    Pipeline completo para ingerir documentos a Azure AI Search.
    
    Flujo:
    1. Escanea carpetas y archivos
    2. Extrae texto de cada archivo
    3. Clasifica el doc_type usando LLM
    4. Divide en chunks con overlap
    5. Genera embeddings para cada chunk
    6. Indexa en Azure AI Search
    """
    
    def __init__(self, config: IngestionConfig):
        """
        Inicializa el pipeline con una configuración.
        
        Args:
            config: Configuración completa del pipeline
        """
        self.config = config
        
        # Inicializar componentes
        self._extractor_factory = ExtractorFactory(
            pdf_max_pages=config.pdf_max_pages,
            docx_max_paragraphs=config.docx_max_paragraphs,
            xlsx_max_sheets=config.xlsx_max_sheets,
            xlsx_max_rows=config.xlsx_max_rows_per_sheet,
        )
        
        self._chunker = OverlapChunker()
        
        # Clientes (se inicializan en execute)
        self._openai_client: Optional[AsyncAzureOpenAI] = None
        self._search_client: Optional[SearchClient] = None
        self._classifier: Optional[LLMClassifier] = None
    
    async def execute(self, source_path: Path, **kwargs) -> PipelineResult:
        """
        Ejecuta el pipeline completo.
        
        Args:
            source_path: Ruta base de documentos (sobrescribe config si se especifica)
            **kwargs: max_files, skip_files, dry_run (sobrescriben config)
            
        Returns:
            PipelineResult con estadísticas
        """
        # Permitir sobrescribir source_path
        if source_path:
            self.config.source_path = source_path
        
        # Sobrescribir parámetros si se especifican
        max_files = kwargs.get("max_files", self.config.max_files)
        skip_files = kwargs.get("skip_files", self.config.skip_files)
        dry_run = kwargs.get("dry_run", self.config.dry_run)
        
        # Inicializar clientes
        await self._initialize_clients()
        
        # Estadísticas
        files_processed = 0
        files_skipped = skip_files
        chunks_generated = 0
        chunks_indexed = 0
        errors = []
        doc_type_counts = {}
        
        try:
            self._print_header()
            
            # Escanear archivos
            all_files = self._scan_files(self.config.source_path, self.config.supported_extensions)
            
            if self.config.verbose:
                print(f"[*] Total archivos encontrados: {len(all_files)}")
                print(f"[*] Skip: {skip_files}, Max: {max_files or 'sin limite'}")
                print("=" * 80)
                print()
            
            # Procesar archivos
            documents_to_index = []
            
            for file_path in all_files:
                # Skip
                if files_skipped > 0:
                    files_skipped -= 1
                    continue
                
                # Límite
                if max_files and files_processed >= max_files:
                    if self.config.verbose:
                        print(f"\n[!] Limite de {max_files} archivos alcanzado")
                    break
                
                try:
                    # Procesar archivo completo
                    docs = await self._process_file(file_path)
                    
                    if docs:
                        documents_to_index.extend(docs)
                        files_processed += 1
                        chunks_generated += len(docs)
                        
                        # Contar por doc_type
                        doc_type = docs[0]["doc_type"]
                        doc_type_counts[doc_type] = doc_type_counts.get(doc_type, 0) + 1
                    
                except Exception as e:
                    error_msg = self._safe_encode(str(e)[:100])
                    errors.append({
                        "file": str(file_path),
                        "error": error_msg
                    })
                    if self.config.verbose:
                        print(f"  [X] Error: {error_msg}")
            
            # Indexar (si no es dry_run)
            if not dry_run and documents_to_index:
                chunks_indexed = await self._index_documents(documents_to_index)
            elif dry_run:
                if self.config.verbose:
                    print(f"\n[*] DRY RUN: No se indexaron {len(documents_to_index)} chunks")
            
            # Resumen
            self._print_summary(
                files_processed,
                chunks_generated,
                chunks_indexed,
                errors,
                doc_type_counts
            )
            
            return PipelineResult(
                success=True,
                files_processed=files_processed,
                chunks_generated=chunks_generated,
                chunks_indexed=chunks_indexed,
                errors=errors,
                metadata={
                    "doc_type_counts": doc_type_counts,
                    "dry_run": dry_run,
                    "source_path": str(self.config.source_path),
                    "index_name": self.config.search_index_name,
                }
            )
            
        except Exception as e:
            if self.config.verbose:
                print(f"\n[X] Error fatal en pipeline: {e}")
                import traceback
                traceback.print_exc()
            
            return PipelineResult(
                success=False,
                files_processed=files_processed,
                chunks_generated=chunks_generated,
                chunks_indexed=chunks_indexed,
                errors=errors + [{"error": "pipeline_fatal", "message": str(e)}],
                metadata={}
            )
        
        finally:
            # Cerrar clientes
            await self._close_clients()
    
    async def _initialize_clients(self):
        """Inicializa clientes de Azure OpenAI y Azure Search."""
        # Azure OpenAI
        self._openai_client = AsyncAzureOpenAI(
            api_key=self.config.openai_api_key,
            api_version=self.config.openai_api_version,
            azure_endpoint=self.config.openai_endpoint,
        )
        
        # Clasificador LLM
        self._classifier = LLMClassifier(
            openai_client=self._openai_client,
            deployment_name=self.config.openai_llm_deployment
        )
        
        # Azure Search
        credential = AzureKeyCredential(self.config.search_api_key)
        self._search_client = SearchClient(
            endpoint=self.config.search_endpoint,
            index_name=self.config.search_index_name,
            credential=credential
        )
    
    async def _close_clients(self):
        """Cierra conexiones de clientes."""
        if self._search_client:
            await self._search_client.close()
        if self._openai_client:
            await self._openai_client.close()
    
    def _scan_files(self, root_path: Path, extensions: List[str]) -> List[Path]:
        """
        Escanea recursivamente buscando archivos con las extensiones especificadas.
        
        Args:
            root_path: Ruta raíz donde buscar
            extensions: Lista de extensiones a buscar
            
        Returns:
            Lista de rutas de archivos encontrados
        """
        files = []
        for ext in extensions:
            files.extend(root_path.rglob(f"*{ext}"))
        
        return sorted(files)
    
    async def _process_file(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Procesa un archivo completo: extrae, clasifica, chunking, embeddings.
        
        Args:
            file_path: Ruta al archivo
            
        Returns:
            Lista de documentos listos para indexar
        """
        # 1. Extraer texto
        extractor = self._extractor_factory.get_extractor(file_path)
        if not extractor:
            return []
        
        extraction_result = extractor.extract(file_path)
        if not extraction_result.success:
            return []
        
        text = extraction_result.text
        
        # 2. Clasificar con LLM
        classification = await self._classifier.classify(
            filename=file_path.name,
            content=text
        )
        
        doc_type = classification.doc_type
        rationale = classification.rationale or ""
        
        # Imprimir progreso
        if self.config.verbose:
            filename_display = self._safe_encode(file_path.name[:40])
            rationale_display = self._safe_encode(rationale[:30])
            print(f"  [+] {filename_display:40} -> {doc_type:25} ({rationale_display})")
        
        # 3. Chunking
        chunk_result = self._chunker.chunk(
            text=text,
            chunk_size=self.config.chunk_size_words,
            overlap=self.config.chunk_overlap_words
        )
        
        chunks = chunk_result.chunks
        
        # Limitar chunks si se especifica
        if self.config.max_chunks_per_file:
            chunks = chunks[:self.config.max_chunks_per_file]
        
        # 4. Generar embeddings y crear documentos
        documents = []
        process_id = file_path.parent.name  # Nombre de la carpeta
        doc_id = file_path.stem
        
        for idx, chunk_text in enumerate(chunks):
            # Generar embedding
            embedding = await self._generate_embedding(chunk_text)
            
            # Crear documento
            chunk_id = self._create_chunk_id(process_id, doc_id, idx)
            
            documento = {
                "id": chunk_id,
                "process_id": process_id,
                "doc_id": doc_id,
                "doc_name": file_path.name,
                "doc_type": doc_type,
                "chunk_index": idx,
                "chunk_total": len(chunks),
                "chunk_name": f"{doc_type}_chunk_{idx}",
                "chunk_text": chunk_text[:4000],  # Limitar tamaño
                "chunk_vector": embedding,
                "utility_class": get_utility_class(doc_type),
                "chunk_tokens": len(chunk_text.split()),
                "chunk_size_target": self.config.chunk_size_words,
                "overlap_target": self.config.chunk_overlap_words,
                "source_path": str(file_path),
            }
            
            documents.append(documento)
        
        return documents
    
    async def _generate_embedding(self, text: str) -> List[float]:
        """Genera embedding para un texto."""
        try:
            response = await self._openai_client.embeddings.create(
                input=text[:8000],  # Limitar tokens
                model=self.config.openai_embedding_deployment
            )
            return response.data[0].embedding
        except Exception as e:
            if self.config.verbose:
                print(f"[!] Error generando embedding: {e}")
            return [0.0] * 1536  # Fallback
    
    def _create_chunk_id(self, process_id: str, doc_id: str, chunk_index: int) -> str:
        """Crea ID único para el chunk."""
        unique_id = str(uuid.uuid4())[:8]
        raw = f"{process_id}_{doc_id}_{chunk_index}_{unique_id}"
        return hashlib.md5(raw.encode()).hexdigest()
    
    async def _index_documents(self, documents: List[Dict]) -> int:
        """
        Indexa documentos en Azure Search por lotes.
        
        Args:
            documents: Lista de documentos a indexar
            
        Returns:
            Número de chunks indexados exitosamente
        """
        if self.config.verbose:
            print(f"\n{'='*80}")
            print(f"[*] Indexando {len(documents)} chunks en lotes de {self.config.batch_size}...")
            print(f"{'='*80}")
        
        indexed_count = 0
        batch_size = self.config.batch_size
        
        for i in range(0, len(documents), batch_size):
            batch = documents[i:i+batch_size]
            
            try:
                await self._search_client.upload_documents(documents=batch)
                indexed_count += len(batch)
                
                if self.config.verbose:
                    print(f"  [OK] Lote {i//batch_size + 1}: {len(batch)} chunks indexados")
            
            except Exception as e:
                if self.config.verbose:
                    print(f"  [X] Error en lote {i//batch_size + 1}: {e}")
                
                # Si es error de storage, detener
                if "quota" in str(e).lower() or "storage" in str(e).lower():
                    if self.config.verbose:
                        print(f"\n[!!] ERROR DE CAPACIDAD: Storage lleno")
                        print(f"     Indexados {indexed_count} chunks antes del error")
                    break
        
        return indexed_count
    
    def _print_header(self):
        """Imprime encabezado del pipeline."""
        if not self.config.verbose:
            return
        
        print("\n" + "=" * 80)
        print("PIPELINE DE INGESTION DE DOCUMENTOS")
        print("=" * 80)
        print(f"[*] Carpeta: {self.config.source_path}")
        print(f"[*] Indice: {self.config.search_index_name}")
        print(f"[*] Endpoint: {self.config.search_endpoint}")
        print(f"[*] Extensiones: {', '.join(self.config.supported_extensions)}")
        print(f"[*] Chunk size: {self.config.chunk_size_words} palabras")
        print(f"[*] Overlap: {self.config.chunk_overlap_words} palabras")
        print(f"[*] Max chunks/archivo: {self.config.max_chunks_per_file or 'sin limite'}")
        print("=" * 80)
        print()
    
    def _print_summary(
        self,
        files_processed: int,
        chunks_generated: int,
        chunks_indexed: int,
        errors: List[Dict],
        doc_type_counts: Dict[str, int]
    ):
        """Imprime resumen final."""
        if not self.config.verbose:
            return
        
        print(f"\n{'='*80}")
        print("[*] RESUMEN FINAL")
        print(f"{'='*80}")
        print(f"  Archivos procesados: {files_processed}")
        print(f"  Chunks generados: {chunks_generated}")
        print(f"  Chunks indexados: {chunks_indexed}")
        print(f"  Errores: {len(errors)}")
        
        if doc_type_counts:
            print(f"\n  Distribucion por doc_type:")
            for doc_type, count in sorted(doc_type_counts.items(), key=lambda x: -x[1]):
                print(f"    - {doc_type:30s}: {count:3d} archivos")
        
        if errors and len(errors) <= 10:
            print(f"\n  Archivos con errores:")
            for error in errors:
                filename = error.get("file", "unknown")[:50]
                error_msg = error.get("error", "unknown")[:50]
                print(f"    - {filename}: {error_msg}")
        elif errors:
            print(f"\n  [!] {len(errors)} archivos con errores (primeros 10 mostrados)")
        
        print(f"\n{'='*80}")
        print("[OK] Pipeline completado!")
        print(f"{'='*80}\n")
    
    @staticmethod
    def _safe_encode(text: str) -> str:
        """Codifica texto de forma segura para PowerShell."""
        return text.encode('ascii', errors='replace').decode('ascii')
