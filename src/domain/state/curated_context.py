"""Chunks de contexto curado (FASE B) como parte del estado de estimación."""

from typing import Optional

from pydantic import BaseModel, Field


class CuratedContextChunk(BaseModel):
    """Fragmento seleccionado para el prompt de clasificación (debug / trazabilidad)."""

    process_id: str = Field(..., description="ID de proceso en el índice")
    doc_id: Optional[str] = Field(default=None, description="ID de documento")
    doc_name: Optional[str] = Field(default=None, description="Nombre de documento")
    doc_type: str = Field(..., description="Tipo de documento (pliego, anexo, etc.)")
    chunk_index: Optional[int] = Field(default=None, description="Índice del chunk en el documento")
    score: float = Field(0.0, description="Score de relevancia")
    content: str = Field("", description="Texto del fragmento (posiblemente truncado en respuesta API)")

    @classmethod
    def from_fase_b_dict(cls, chunk: dict) -> "CuratedContextChunk":
        """Construye desde el dict interno de FASE B / select_balanced_chunks."""
        return cls(
            process_id=str(chunk.get("process_id", "") or ""),
            doc_id=chunk.get("doc_id"),
            doc_name=chunk.get("doc_name"),
            doc_type=str(chunk.get("doc_type", "") or ""),
            chunk_index=chunk.get("chunk_index"),
            score=float(chunk.get("score", 0.0) or 0.0),
            content=str(chunk.get("content", "") or ""),
        )
