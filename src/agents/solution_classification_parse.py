"""Parseo de la respuesta LLM para SolutionClassificationAgent."""

from __future__ import annotations

import logging
import os
import tempfile
from datetime import datetime

from src.shared.llm_json import fix_mojibake_spanish, robust_extract_json_dict


def _truncate_for_log(text: str, max_chars: int = 800) -> str:
    t = text.replace("\n", " ")
    return t if len(t) <= max_chars else t[:max_chars] + "..."


def parse_solution_classification_response(
    raw_response: str,
    logger: logging.Logger,
) -> dict:
    cleaned_response = fix_mojibake_spanish(raw_response)
    parsed = robust_extract_json_dict(cleaned_response)
    if parsed is None:
        preview = _truncate_for_log(cleaned_response)
        logger.error("Could not parse JSON from response. Raw preview: %s", preview)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        debug_file = os.path.join(
            tempfile.gettempdir(),
            f"llm_response_error_solution_classification_{timestamp}.txt",
        )
        try:
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(cleaned_response)
            logger.error("Full response saved to: %s", debug_file)
        except OSError as e:
            logger.error("Could not save debug file: %s", e)
        raise ValueError("Could not parse JSON from response")

    if "solution_profile" not in parsed:
        raise ValueError("Missing 'solution_profile' key in LLM response")
    if "workbook_json" not in parsed:
        raise ValueError("Missing 'workbook_json' key in LLM response")

    workbook = parsed["workbook_json"]
    if "sheets" not in workbook:
        raise ValueError("Missing 'sheets' key in workbook_json")
    if not isinstance(workbook["sheets"], list):
        raise ValueError("workbook_json['sheets'] must be a list")

    logger.info("Parsed response with %s sheets", len(workbook["sheets"]))
    return parsed
