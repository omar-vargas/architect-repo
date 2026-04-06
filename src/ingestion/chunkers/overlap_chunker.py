"""
Chunker que divide texto usando overlap de palabras.

Implementación simple y efectiva para dividir texto en fragmentos
con solapamiento entre chunks consecutivos.
"""

from src.ingestion.chunkers.base_chunker import BaseChunker, ChunkResult


class OverlapChunker(BaseChunker):
    """Chunker que divide texto por palabras con overlap configurable."""
    
    @property
    def unit_type(self) -> str:
        """Tipo de unidad: palabras."""
        return "words"
    
    def chunk(
        self,
        text: str,
        chunk_size: int,
        overlap: int = 0,
        **kwargs
    ) -> ChunkResult:
        """
        Divide el texto en chunks usando palabras con overlap.
        
        Args:
            text: Texto a dividir
            chunk_size: Número de palabras por chunk
            overlap: Número de palabras de overlap entre chunks
            **kwargs: Parámetros adicionales (no usados)
            
        Returns:
            ChunkResult con los chunks generados
        """
        if not text or not text.strip():
            return ChunkResult(
                chunks=[],
                total_chunks=0,
                metadata={"empty_input": True}
            )
        
        # Validar parámetros
        if chunk_size <= 0:
            raise ValueError(f"chunk_size debe ser > 0, recibido: {chunk_size}")
        
        if overlap < 0:
            raise ValueError(f"overlap debe ser >= 0, recibido: {overlap}")
        
        if overlap >= chunk_size:
            raise ValueError(
                f"overlap ({overlap}) debe ser menor que chunk_size ({chunk_size})"
            )
        
        # Dividir en palabras
        words = text.split()
        total_words = len(words)
        
        if total_words == 0:
            return ChunkResult(
                chunks=[],
                total_chunks=0,
                metadata={"total_words": 0}
            )
        
        # Si el texto es más corto que un chunk, devolver todo
        if total_words <= chunk_size:
            return ChunkResult(
                chunks=[text],
                total_chunks=1,
                metadata={
                    "total_words": total_words,
                    "avg_chunk_words": total_words,
                    "single_chunk": True
                }
            )
        
        # Generar chunks con overlap
        chunks = []
        i = 0
        step = chunk_size - overlap  # Cuánto avanzar en cada iteración
        
        while i < total_words:
            # Tomar chunk_size palabras desde la posición i
            chunk_words = words[i:i + chunk_size]
            chunk_text = ' '.join(chunk_words)
            chunks.append(chunk_text)
            
            # Avanzar 'step' palabras (considerando overlap)
            i += step
        
        # Metadata
        chunk_word_counts = [len(chunk.split()) for chunk in chunks]
        avg_chunk_words = sum(chunk_word_counts) / len(chunk_word_counts) if chunks else 0
        
        return ChunkResult(
            chunks=chunks,
            total_chunks=len(chunks),
            metadata={
                "total_words": total_words,
                "chunk_size": chunk_size,
                "overlap": overlap,
                "step": step,
                "avg_chunk_words": round(avg_chunk_words, 2),
                "min_chunk_words": min(chunk_word_counts) if chunk_word_counts else 0,
                "max_chunk_words": max(chunk_word_counts) if chunk_word_counts else 0,
            }
        )
