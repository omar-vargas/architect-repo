"""Utilities for extracting/repairing JSON from LLM responses.

Goal: keep agents small by centralizing best-effort JSON parsing logic.
"""

from __future__ import annotations

import json
import re
from typing import Any

from src.shared.utils import extract_json_from_text


def fix_mojibake_spanish(text: str) -> str:
    """Fix common double-encoded Spanish mojibake (best-effort)."""
    cleaned = text
    try:
        if any(token in cleaned for token in ["\u00c3", "\u00c2"]):
            try:
                cleaned = cleaned.encode("latin-1").decode("utf-8")
            except (UnicodeDecodeError, UnicodeEncodeError):
                # Fallback replacements for common Spanish chars
                encoding_fixes = {
                    "\u00c3\u00b1": "\u00f1",
                    "\u00c3\u00b3": "\u00f3",
                    "\u00c3\u00a1": "\u00e1",
                    "\u00c3\u00a9": "\u00e9",
                    "\u00c3\u00ad": "\u00ed",
                    "\u00c3\u00ba": "\u00fa",
                    "\u00c3\u0081": "\u00c1",
                    "\u00c3\u0089": "\u00c9",
                    "\u00c3\u008d": "\u00cd",
                    "\u00c3\u0093": "\u00d3",
                    "\u00c3\u009a": "\u00da",
                    "\u00c3\u0091": "\u00d1",
                    "\u00c2\u00bf": "\u00bf",
                    "\u00c2\u00a1": "\u00a1",
                }
                for bad, good in encoding_fixes.items():
                    cleaned = cleaned.replace(bad, good)
    except Exception:
        # Keep original text if repair fails.
        return text
    return cleaned


def _strip_json_comments(text: str) -> str:
    # Remove single-line comments (// ...)
    without_single = re.sub(r"//.*?$", "", text, flags=re.MULTILINE)
    # Remove multi-line comments (/* ... */)
    return re.sub(r"/\*.*?\*/", "", without_single, flags=re.DOTALL)


def _normalize_json_text(text: str) -> str:
    normalized = text.strip().lstrip("\ufeff")
    if normalized.lower().startswith("json"):
        normalized = normalized[4:].strip()

    # Normalize common unicode quotes and remove trailing commas.
    normalized = (
        normalized.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )
    normalized = re.sub(r",\s*([}\]])", r"\1", normalized)
    return normalized


def _extract_balanced_json_objects(text: str) -> list[str]:
    """Return JSON object candidates using balanced-brace scan (best-effort)."""
    candidates: list[str] = []
    start_idx: int | None = None
    depth = 0
    in_string = False
    escaped = False

    for i, ch in enumerate(text):
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
            continue

        if ch == "{":
            if depth == 0:
                start_idx = i
            depth += 1
        elif ch == "}":
            if depth == 0:
                continue
            depth -= 1
            if depth == 0 and start_idx is not None:
                candidates.append(text[start_idx : i + 1])
                start_idx = None

    return candidates


def _try_json_loads_best_effort(text: str) -> dict[str, Any] | None:
    """Best-effort parse JSON into a dict."""
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass

    # Parse with normalized/cleaned text
    cleaned = _strip_json_comments(text)
    cleaned = _normalize_json_text(cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def try_json_loads_best_effort(text: str) -> dict[str, Any] | None:
    """Public wrapper around the best-effort JSON loading."""
    return _try_json_loads_best_effort(text)


def robust_extract_json_dict(text: str) -> dict[str, Any] | None:
    """Extract a JSON dictionary from an LLM response, even if malformed."""
    # 1) Existing simple extractor (direct / fenced / outer braces)
    parsed = extract_json_from_text(text)
    if isinstance(parsed, dict):
        return parsed

    # 2) Remove markdown fences and retry
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    parsed = _try_json_loads_best_effort(cleaned)
    if isinstance(parsed, dict):
        return parsed

    # 3) Try simple extractor on cleaned text
    parsed = extract_json_from_text(cleaned)
    if isinstance(parsed, dict):
        return parsed

    # 4) Candidate scan (multiple JSON objects)
    for candidate in _extract_balanced_json_objects(cleaned):
        parsed = _try_json_loads_best_effort(candidate)
        if isinstance(parsed, dict):
            return parsed
        parsed = extract_json_from_text(candidate)
        if isinstance(parsed, dict):
            return parsed

    return None


def extract_balanced_json_objects(text: str) -> list[str]:
    """Public wrapper for balanced-brace JSON object candidates."""
    return _extract_balanced_json_objects(text)

