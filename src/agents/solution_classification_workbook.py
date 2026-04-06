"""Post-procesado de workbook JSON para SolutionClassificationAgent."""

from __future__ import annotations

import logging
from typing import Any, Optional

from src.agents.solution_classification_catalog import (
    CAPTURE_VALUE_CATEGORIES,
    CAPTURE_VALUE_CATEGORY_KEYWORDS,
    CAPTURE_VALUE_KPIS,
    CAPTURE_VALUE_OPTIONS,
    DEFAULT_CAPTURE_VALUE_MAPPING,
    DEFAULT_VALUE_GENERATION_MAPPING,
    VALUE_GENERATION_ATTRIBUTES,
    VALUE_GENERATION_CATEGORIES,
    VALUE_GENERATION_CATEGORY_KEYWORDS,
    VALUE_GENERATION_KPIS,
)
from src.domain.estimacion_pert import (
    build_estimacion_pert_rows,
    extract_estrategia_rows_from_workbook,
    merge_estimacion_pert_into_workbook,
)
from src.domain.estrategia_implementacion import (
    ESTRATEGIA_SHEET_NAME,
    build_estrategia_implementacion,
    merge_estrategia_into_workbook,
    validate_and_normalize_estrategia_rows,
)
from src.domain.state.project_estimation_state import ProjectEstimationState


def truncate_content(content: str, max_chars: int = 800) -> str:
    if len(content) <= max_chars:
        return content
    return content[:max_chars] + "..."


def build_business_context_block(context_data: dict[str, str]) -> str:
    if not context_data:
        return "No especificado"

    ordered_labels = [
        ("client_name", "Cliente"),
        ("business_area", "Unidad/Area de Negocio/Area Solicitante"),
        ("strategic_manager", "Patrocinador de negocio/Responsable estrategico"),
        ("impacted_area", "Area Impactada"),
        ("project_objective", "Objetivo del Proyecto"),
        ("initiative_type", "Tipo Iniciativa"),
        ("need_type", "Tipo Necesidad"),
        ("priority", "Prioridad"),
        ("horizon", "Horizonte"),
    ]

    lines = []
    for key, label in ordered_labels:
        value = str(context_data.get(key, "")).strip()
        if value:
            lines.append(f"- {label}: {value}")

    return "\n".join(lines) if lines else "No especificado"


def _normalized_profile_text(
    state: ProjectEstimationState, profile_data: dict[str, Any]
) -> str:
    ctx = state.project_context
    text_parts: list[str] = []
    if ctx:
        text_parts.extend(
            [
                ctx.project_name,
                ctx.client_name,
                ctx.sector,
                ctx.requirements_summary,
                " ".join(ctx.business_drivers or []),
                " ".join(ctx.technical_drivers or []),
                " ".join(ctx.constraints or []),
                " ".join(ctx.existing_systems or []),
            ]
        )
    text_parts.extend(
        [
            str(profile_data.get("solution_summary", "")),
            " ".join(str(x) for x in profile_data.get("key_differentiators", []) or []),
            " ".join(str(x) for x in profile_data.get("technical_challenges", []) or []),
        ]
    )
    return " ".join(part for part in text_parts if part).lower()


def build_value_generation_rows(
    state: ProjectEstimationState, profile_data: dict[str, Any]
) -> list[dict[str, str]]:
    normalized_text = _normalized_profile_text(state, profile_data)
    rows: list[dict[str, str]] = []
    for category in VALUE_GENERATION_CATEGORIES:
        keywords = VALUE_GENERATION_CATEGORY_KEYWORDS.get(category, [])
        applies = any(keyword in normalized_text for keyword in keywords)
        attribute, kpi = DEFAULT_VALUE_GENERATION_MAPPING[category]

        if attribute not in VALUE_GENERATION_ATTRIBUTES:
            attribute = VALUE_GENERATION_ATTRIBUTES[0]
        if kpi not in VALUE_GENERATION_KPIS:
            kpi = VALUE_GENERATION_KPIS[0]

        rows.append(
            {
                "categoria": category,
                "atributo_generacion_valor": attribute,
                "indicador_kpi": kpi,
                "aplica": "Si" if applies else "No",
            }
        )
    return rows


def inject_value_generation_sheet(
    workbook_json: dict[str, Any], rows: list[dict[str, str]]
) -> dict[str, Any]:
    sheets = workbook_json.get("sheets", [])
    if not isinstance(sheets, list):
        return workbook_json

    new_sheet = {
        "name": "6. GENERACION DE VALOR",
        "rows": rows,
    }

    def normalize_name(name: Any) -> str:
        return str(name or "").strip().lower()

    plan_aliases = {
        "6. plan de equipo",
        "plan de equipo",
        "6. generacion de valor",
        "generacion de valor",
    }

    replace_idx: Optional[int] = None
    risk_idx: Optional[int] = None
    for idx, sheet in enumerate(sheets):
        if not isinstance(sheet, dict):
            continue
        sheet_name = normalize_name(sheet.get("name", ""))
        if sheet_name in plan_aliases:
            replace_idx = idx
        if "riesgos" in sheet_name:
            risk_idx = idx

    if replace_idx is not None:
        sheets[replace_idx] = new_sheet
    elif risk_idx is not None:
        sheets.insert(risk_idx, new_sheet)
    else:
        sheets.append(new_sheet)

    workbook_json["sheets"] = sheets
    workbook_json["generacion_valor"] = rows
    return workbook_json


def build_capture_value_rows(
    state: ProjectEstimationState, profile_data: dict[str, Any]
) -> list[dict[str, str]]:
    normalized_text = _normalized_profile_text(state, profile_data)
    rows: list[dict[str, str]] = []
    for category in CAPTURE_VALUE_CATEGORIES:
        keywords = CAPTURE_VALUE_CATEGORY_KEYWORDS.get(category, [])
        applies = any(keyword in normalized_text for keyword in keywords)
        value, kpi = DEFAULT_CAPTURE_VALUE_MAPPING[category]

        if value not in CAPTURE_VALUE_OPTIONS:
            value = CAPTURE_VALUE_OPTIONS[0]
        if kpi not in CAPTURE_VALUE_KPIS:
            kpi = CAPTURE_VALUE_KPIS[0]

        rows.append(
            {
                "categoria": category,
                "valor": value,
                "indicador_kpi": kpi,
                "aplica": "Si" if applies else "No",
            }
        )
    return rows


def validate_and_normalize_capture_value_rows(
    rows: list[dict[str, Any]],
) -> list[dict[str, str]]:
    rows_by_category: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        category = str(row.get("categoria", "")).strip()
        if category in CAPTURE_VALUE_CATEGORIES and category not in rows_by_category:
            rows_by_category[category] = row

    normalized_rows: list[dict[str, str]] = []
    for category in CAPTURE_VALUE_CATEGORIES:
        source = rows_by_category.get(category, {})
        default_value, default_kpi = DEFAULT_CAPTURE_VALUE_MAPPING[category]

        value = str(source.get("valor", default_value)).strip()
        if value not in CAPTURE_VALUE_OPTIONS:
            value = default_value

        kpi = str(source.get("indicador_kpi", default_kpi)).strip()
        if kpi not in CAPTURE_VALUE_KPIS:
            kpi = default_kpi

        applies_raw = str(source.get("aplica", "No")).strip().lower()
        applies = "Si" if applies_raw in {"si", "sí"} else "No"

        normalized_rows.append(
            {
                "categoria": category,
                "valor": value,
                "indicador_kpi": kpi,
                "aplica": applies,
            }
        )

    return normalized_rows


def inject_capture_value_sheet(
    workbook_json: dict[str, Any], rows: list[dict[str, str]]
) -> dict[str, Any]:
    sheets = workbook_json.get("sheets", [])
    if not isinstance(sheets, list):
        return workbook_json

    new_sheet = {
        "name": "7. CAPTURA DE VALOR",
        "rows": rows,
    }

    def normalize_name(name: Any) -> str:
        return str(name or "").strip().lower()

    capture_aliases = {
        "7. captura de valor",
        "captura de valor",
        "captura_valor",
    }

    capture_idx: Optional[int] = None
    risk_idx: Optional[int] = None
    for idx, sheet in enumerate(sheets):
        if not isinstance(sheet, dict):
            continue
        sheet_name = normalize_name(sheet.get("name", ""))
        if sheet_name in capture_aliases:
            capture_idx = idx
        if "riesgos" in sheet_name:
            risk_idx = idx

    if capture_idx is not None:
        sheets[capture_idx] = new_sheet
    elif risk_idx is not None:
        sheets.insert(risk_idx, new_sheet)
        risk_sheet = sheets[risk_idx + 1]
        if isinstance(risk_sheet, dict):
            risk_sheet["name"] = "8- Riesgos"
    else:
        sheets.append(new_sheet)

    workbook_json["sheets"] = sheets
    workbook_json["captura_valor"] = rows
    return workbook_json


def normalize_sheet_name(name: Any) -> str:
    return str(name or "").strip().lower()


def extract_sheet_rows(
    sheets: list[Any],
    aliases: set[str],
) -> list[dict[str, Any]] | None:
    for sh in sheets:
        if not isinstance(sh, dict):
            continue
        if normalize_sheet_name(sh.get("name")) in aliases:
            rows = sh.get("rows", [])
            return rows if isinstance(rows, list) else None
    return None


def build_estrategia_context(
    state: ProjectEstimationState,
    profile_data: dict[str, Any],
) -> dict[str, Any]:
    ctx = state.project_context
    tech = profile_data.get("technology_stack", {}) if isinstance(profile_data, dict) else {}
    return {
        "project_name": getattr(ctx, "project_name", None) if ctx else None,
        "sector": getattr(ctx, "sector", None) if ctx else None,
        "requirements_summary": getattr(ctx, "requirements_summary", None) if ctx else None,
        "solution_summary": str(profile_data.get("solution_summary", "")),
        "stack_backend": tech.get("backend", []) if isinstance(tech, dict) else [],
        "stack_frontend": tech.get("frontend", []) if isinstance(tech, dict) else [],
    }


def inject_estrategia_implementacion_sheet(
    workbook_json: dict[str, Any],
    state: ProjectEstimationState,
    profile_data: dict[str, Any],
    logger: logging.Logger,
) -> dict[str, Any]:
    sheets = workbook_json.get("sheets")
    if not isinstance(sheets, list):
        return workbook_json

    target_aliases = {
        normalize_sheet_name(ESTRATEGIA_SHEET_NAME),
        "5. estrategia de implementacion",
        "5. estrategia de implementación",
    }

    raw_rows = extract_sheet_rows(sheets, target_aliases)
    strategy_context = build_estrategia_context(state, profile_data)

    estrategia_rows = validate_and_normalize_estrategia_rows(raw_rows)
    used_llm = estrategia_rows is not None
    if not used_llm:
        logger.warning(
            "HOJA 5 estrategia inválida o ausente: reconstruyendo con builder determinista."
        )
        estrategia_rows = build_estrategia_implementacion(strategy_context)
    else:
        logger.info(
            "HOJA 5 estrategia validada desde LLM (%s filas).",
            len(estrategia_rows or []),
        )

    return merge_estrategia_into_workbook(workbook_json, estrategia_rows or [])


def postprocess_workbook_after_llm(
    workbook_json: dict[str, Any],
    state: ProjectEstimationState,
    profile_data: dict[str, Any],
    logger: logging.Logger,
) -> dict[str, Any]:
    """Estrategia, PERT, generación y captura de valor (orden actual del agente)."""
    w = inject_estrategia_implementacion_sheet(
        workbook_json, state, profile_data, logger
    )
    estrategia_rows = extract_estrategia_rows_from_workbook(w)
    pert_rows = build_estimacion_pert_rows(estrategia_rows)
    w = merge_estimacion_pert_into_workbook(w, pert_rows)
    w = inject_value_generation_sheet(w, build_value_generation_rows(state, profile_data))
    capture_rows = build_capture_value_rows(state, profile_data)
    w = inject_capture_value_sheet(w, validate_and_normalize_capture_value_rows(capture_rows))
    return w
