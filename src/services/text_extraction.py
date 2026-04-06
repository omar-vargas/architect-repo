"""Extracción de texto desde archivos subidos (Fase 0 / preventa)."""

from __future__ import annotations

import logging
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".txt", ".xlsx"})

# Límite por archivo para evitar cargas excesivas (20 MiB)
MAX_FILE_BYTES = 20 * 1024 * 1024


def consolidate_raw_text(manual_text: str, file_parts: list[tuple[str, str]]) -> str:
    """
    Combina texto manual y el contenido extraído de cada archivo en un único bloque.

    Si no hay archivos, devuelve solo el texto manual (sin prefijos), para no alterar
    el flujo histórico JSON-only.
    """
    manual = (manual_text or "").strip()
    if not file_parts:
        return manual
    blocks: list[str] = []
    if manual:
        blocks.append("--- Texto manual ---\n" + manual)
    for filename, text in file_parts:
        t = (text or "").strip()
        if t:
            blocks.append(f"--- Archivo: {filename} ---\n{t}")
    return "\n\n".join(blocks)


def _suffix(filename: str) -> str:
    return Path(filename or "").suffix.lower()


def extract_text_from_bytes(filename: str, data: bytes) -> str:
    """
    Extrae texto legible según la extensión del archivo.

    Raises:
        ValueError: extensión no soportada o demasiado grande.
    """
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(
            f"El archivo {filename!r} supera el tamaño máximo permitido ({MAX_FILE_BYTES // (1024 * 1024)} MiB)"
        )
    ext = _suffix(filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Tipo de archivo no permitido: {ext or '(sin extensión)'}. "
            f"Use: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    if ext == ".txt":
        return _extract_txt(data)
    if ext == ".pdf":
        return _extract_pdf(data)
    if ext == ".docx":
        return _extract_docx(data)
    if ext == ".xlsx":
        return _extract_xlsx(data)
    raise ValueError(f"No se pudo procesar la extensión {ext}")


def _extract_txt(data: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    parts: list[str] = []
    for page in reader.pages:
        t = page.extract_text()
        if t and t.strip():
            parts.append(t.strip())
    return "\n\n".join(parts)


def _extract_docx(data: bytes) -> str:
    from docx import Document

    doc = Document(BytesIO(data))
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    return "\n".join(lines)


def _extract_xlsx(data: bytes) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(BytesIO(data), read_only=True, data_only=True)
    lines: list[str] = []
    try:
        for sheet in wb.worksheets:
            lines.append(f"## Hoja: {sheet.title}")
            for row in sheet.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                if any(x.strip() for x in cells):
                    lines.append("\t".join(cells))
    finally:
        wb.close()
    return "\n".join(lines)


async def extract_text_from_upload(file: UploadFile) -> tuple[str, str]:
    """
    Lee un UploadFile y devuelve (nombre_archivo, texto_extraído).

    Raises:
        ValueError: archivo vacío, tipo no soportado o error de extracción.
    """
    filename = file.filename or "documento"
    data = await file.read()
    if not data:
        raise ValueError(f"El archivo {filename!r} está vacío")
    text = extract_text_from_bytes(filename, data)
    return filename, text
