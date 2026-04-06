"""Tests para consolidación y extracción básica."""

from src.services.text_extraction import consolidate_raw_text, extract_text_from_bytes


def test_consolidate_manual_only_no_prefix():
    assert consolidate_raw_text("hola mundo " * 10, []) == "hola mundo " * 10


def test_consolidate_manual_and_files():
    out = consolidate_raw_text("manual", [("a.txt", "contenido archivo")])
    assert "--- Texto manual ---" in out
    assert "manual" in out
    assert "--- Archivo: a.txt ---" in out
    assert "contenido archivo" in out


def test_extract_txt_bytes():
    text = extract_text_from_bytes("nota.txt", b"Hola UTF-8 \xc3\xb1")
    assert "Hola UTF-8" in text
