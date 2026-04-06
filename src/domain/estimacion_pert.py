"""Build and merge 'Estimación PERT' sheet from 'Estrategia de Implementación'."""

from __future__ import annotations

import re
from collections import OrderedDict
from typing import Any


ESTIMACION_PERT_SHEET_NAME = "9. ESTIMACION PERT"
ESTRATEGIA_SHEET_ALIASES = {
    "5. estrategia de implementacion",
    "5. estrategia de implementación",
    "estrategia de implementacion",
    "estrategia de implementación",
}

PERT_ROW_KEYS: tuple[str, ...] = (
    "feature",
    "historia_usuario",
    "fase_proyecto",
    "actividad",
    "perfil",
    "tiempo_probable_sr",
    "tiempo_probable",
    "tiempo_riesgo",
    "tiempo_probable_cr",
    "tiempo_optimista",
    "tiempo_pesimista",
    "tiempo_actividad",
)

# Catálogos (valores permitidos)
FASE_PROYECTO_CATALOGO = {
    # PLANEACIÓN
    "Diseño",
    "Estimación",
    "Arquitectura",
    "Prototipado",
    "Diseño visuales y experiencia",
    "Gestión de la configuración",
    "Ceremonias",
    # ANALISIS
    "Analisis - construcción HU",
    "Analisis - refinamiento HU",
    # CONSTRUCCIÓN
    "Desarrollo Frontend Web",
    "Pruebas Unitarias Front",
    "Desarrollo Back",
    "Pruebas Unitarias Back",
    "Desarrollo Integración",
    "Pruebas Unitarias Integración",
    "Creación de Pipelines CI",
    "Creación de Pipelines CD",
    "Generación de instaladores",
    "Inspección de Código",
    "Inspección de Diseño",
    "Manual de Instalación",
    "Manual de Operación",
    "Manual de Usuario",
    "Manual Técnico",
    "Preparación capacitaciones",
    "Preparación de ambientes de desarrollo",
    "Preparación de ambientes de pruebas",
    "Configuración ambientes en nube",
    # PRUEBAS
    "Ejecución Pruebas de integración",
    "Ejecución Pruebas de Aceptación BACK",
    "Ejecución Pruebas de Aceptación FRONT",
    "Ejecución pruebas Automatizadas - IA",
    "Ejecución Pruebas de seguridad",
    "Ejecución No funcionales",
    "Diseño de casos de prueba",
    "Diseño de Plan de pruebas",
    "Pruebas Unitarias",
    "Verificación de versión",
    "Ajustes Pruebas de Aceptación",
    # ENTREGA
    "Acompañamiento paso a producción",
    "Acompañamiento ambiente de pruebas",
    "Capacitación Funcional",
    "Capacitación Técnica",
}

PERFILES_CATALOGO = {
    # Dev
    "Front",
    "Back",
    "Integración",
    "Base de datos",
    "Analítica",
    "Científicos de datos",
    "Automatización",
    "IA",
    "Fullstack",
    # QA/Análisis
    "Analista de pruebas",
    "Analista automatizador",
    "Analista de requerimientos",
    # Liderazgo
    "Líder de entrega",
    "Líder de servicio",
    "Scrum master",
    "Líder de pruebas",
    "Gerente de proyecto",
    "Líder de chapter",
    # UX/CX/UI
    "UX",
    "CX",
    "UI",
}


# 3-6 actividades por fila de estrategia
ACTIVITY_TEMPLATES_BY_FASE: dict[str, list[tuple[str, str, str, int]]] = {
    # (fase_proyecto, actividad, perfil, tiempo_probable_sr_horas)
    "Descubrimiento": [
        ("Analisis - construcción HU", "Descomposición de historia y criterios de aceptación", "Analista de requerimientos", 8),
        ("Analisis - refinamiento HU", "Refinamiento técnico de requerimientos y dependencias", "Líder de entrega", 6),
        ("Estimación", "Estimación base de esfuerzo y riesgos técnicos", "Gerente de proyecto", 6),
        ("Arquitectura", "Definición inicial de componentes y contratos", "Líder de chapter", 8),
    ],
    "Diseño": [
        ("Diseño", "Diseño técnico detallado por componente", "Líder de chapter", 10),
        ("Prototipado", "Prototipo funcional para validación temprana", "Fullstack", 12),
        ("Diseño visuales y experiencia", "Diseño de interacción y flujo de usuario", "UX", 8),
        ("Ceremonias", "Alineación sprint planning y criterios de done", "Scrum master", 4),
    ],
    "Construccion": [
        ("Desarrollo Back", "Implementación de lógica de negocio y endpoints", "Back", 14),
        ("Desarrollo Frontend Web", "Construcción de interfaz y validaciones de cliente", "Front", 12),
        ("Desarrollo Integración", "Integración con servicios externos y adaptadores", "Integración", 10),
        ("Creación de Pipelines CI", "Automatización de build y análisis estático", "Automatización", 8),
        ("Inspección de Código", "Revisión técnica y control de calidad de código", "Líder de chapter", 6),
    ],
    "Pruebas": [
        ("Diseño de casos de prueba", "Diseño de casos funcionales y técnicos por historia", "Analista de pruebas", 8),
        ("Ejecución Pruebas de integración", "Pruebas de integración entre módulos y servicios", "Analista de pruebas", 10),
        ("Ejecución Pruebas de Aceptación BACK", "Validación de criterios de aceptación en backend", "Analista de pruebas", 8),
        ("Ejecución Pruebas de Aceptación FRONT", "Validación de criterios de aceptación en frontend", "Analista de pruebas", 8),
        ("Ajustes Pruebas de Aceptación", "Corrección de hallazgos y revalidación", "Back", 6),
    ],
    "Despliegue": [
        ("Acompañamiento ambiente de pruebas", "Soporte al despliegue y estabilización en QA", "Líder de servicio", 6),
        ("Creación de Pipelines CD", "Automatización de despliegues controlados", "Automatización", 8),
        ("Acompañamiento paso a producción", "Paso a producción y monitoreo inicial", "Líder de entrega", 8),
        ("Capacitación Funcional", "Capacitación de usuarios y operación funcional", "CX", 6),
        ("Capacitación Técnica", "Transferencia técnica y operación de soporte", "Líder de chapter", 6),
    ],
}


def _normalize_name(name: Any) -> str:
    return str(name or "").strip().lower()


def _format_hours(hours: float) -> str:
    if float(hours).is_integer():
        return f"{int(hours)} horas"
    return f"{hours:.1f} horas"


def pert_tiempo_esperado_horas(
    tiempo_optimista_h: float,
    tiempo_probable_h: float,
    tiempo_pesimista_h: float,
) -> float:
    """
    Duración esperada PERT (no proviene del LLM).

    (Tiempo_optimista + 4 * tiempo_probable + Tiempo_pesimista) / 6
    """
    return round(
        (tiempo_optimista_h + 4.0 * tiempo_probable_h + tiempo_pesimista_h) / 6.0,
        1,
    )


def _parse_hours_to_float(raw: Any) -> float | None:
    """Interpreta celdas como '8 horas', '1.5 horas' o '2 días' (1 día = 8 h)."""
    text = str(raw or "").strip().lower().replace(",", ".")
    if not text:
        return None
    parts = text.split()
    try:
        amount = float(parts[0])
    except ValueError:
        return None
    if "día" in text or "dias" in text or "días" in text:
        return amount * 8.0
    if "hora" in text or "hr" in text or len(parts) == 1:
        return amount
    return amount


def recompute_tiempo_actividad_row(row: dict[str, Any]) -> dict[str, Any]:
    """
    Fija ``tiempo_actividad`` solo con la fórmula PERT a partir de optimista / probable / pesimista.

    ``tiempo_probable`` (columna visibilizada como tiempo más probable sin riesgo) tiene prioridad;
    si falta, se usa ``tiempo_probable_sr``.
    """
    o = _parse_hours_to_float(row.get("tiempo_optimista"))
    m = _parse_hours_to_float(row.get("tiempo_probable"))
    if m is None:
        m = _parse_hours_to_float(row.get("tiempo_probable_sr"))
    p = _parse_hours_to_float(row.get("tiempo_pesimista"))
    if o is None or m is None or p is None:
        return row
    pert = pert_tiempo_esperado_horas(o, m, p)
    out = dict(row)
    out["tiempo_actividad"] = _format_hours(pert)
    return out


def _risk_label(base_hours: int) -> str:
    if base_hours >= 12:
        return "Alto"
    if base_hours >= 8:
        return "Medio"
    return "Bajo"


def _build_time_fields(base_hours: int) -> dict[str, str]:
    """Build O/M/P and derived PERT values in hours.

    O < M < P is guaranteed. ``tiempo_actividad`` es siempre (O + 4*M + P) / 6 (PERT).
    """
    m = float(base_hours)
    o = max(1.0, round(m * 0.7, 1))
    p = round(m * 1.6, 1)
    # tiempo probable con riesgo: M ajustado por mitad del spread hacia P
    cr = round(m + ((p - m) * 0.5), 1)
    pert = pert_tiempo_esperado_horas(o, m, p)
    return {
        "tiempo_optimista": _format_hours(o),
        "tiempo_probable_sr": _format_hours(m),
        # Alias explícito para visualización: "Tiempo probable" = "sin riesgo"
        "tiempo_probable": _format_hours(m),
        "tiempo_pesimista": _format_hours(p),
        "tiempo_probable_cr": _format_hours(cr),
        "tiempo_actividad": _format_hours(pert),
        "tiempo_riesgo": _risk_label(base_hours),
    }


def _extract_subtasks(raw: Any) -> list[str]:
    """Extract possible subtasks from estrategia.actividades_principales."""
    text = str(raw or "").strip()
    if not text:
        return []

    # Normalize bullet separators and split
    normalized = text.replace("\r", "\n")
    normalized = normalized.replace("•", "\n").replace(";", "\n")
    normalized = re.sub(r"\n\s*-\s*", "\n", normalized)

    parts = []
    for chunk in normalized.split("\n"):
        for item in chunk.split(","):
            cleaned = item.strip(" -\t")
            if len(cleaned) >= 4:
                parts.append(cleaned)

    # Deduplicate preserving order
    dedup = list(OrderedDict((p, None) for p in parts).keys())
    return dedup


def extract_estrategia_rows_from_workbook(workbook_json: dict[str, Any]) -> list[dict[str, Any]]:
    sheets = workbook_json.get("sheets", [])
    if not isinstance(sheets, list):
        return []

    for sh in sheets:
        if not isinstance(sh, dict):
            continue
        if _normalize_name(sh.get("name")) in ESTRATEGIA_SHEET_ALIASES:
            rows = sh.get("rows", [])
            return rows if isinstance(rows, list) else []
    return []


def build_estimacion_pert_rows(
    estrategia_rows: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Expand each unique (feature + historia_usuario + fase) into 3-6 PERT activities."""
    # Deduplicate preserving order to avoid exploding duplicates verbatim
    unique_items: "OrderedDict[tuple[str, str, str], dict[str, Any]]" = OrderedDict()
    for row in estrategia_rows:
        if not isinstance(row, dict):
            continue
        feature = str(row.get("feature", "")).strip()
        historia = str(row.get("historia_usuario", "")).strip()
        fase = str(row.get("fase", "")).strip()
        if feature and historia and fase:
            unique_items[(feature, historia, fase)] = row

    pert_rows: list[dict[str, str]] = []
    for (feature, historia, fase), estrategia_row in unique_items.items():
        templates = ACTIVITY_TEMPLATES_BY_FASE.get(fase) or ACTIVITY_TEMPLATES_BY_FASE["Construccion"]
        subtasks = _extract_subtasks(estrategia_row.get("actividades_principales"))

        # Cuando hay subtareas explícitas, insertar las filas que correspondan.
        # Mínimo 3 actividades por historia.
        if subtasks:
            target_count = max(3, len(subtasks))
            activities_plan: list[tuple[str, str, str, int]] = []
            for idx in range(target_count):
                fase_proyecto, actividad_base, perfil, base_hours = templates[idx % len(templates)]
                subtask = subtasks[idx] if idx < len(subtasks) else actividad_base
                activities_plan.append(
                    (
                        fase_proyecto,
                        f"Tarea: {subtask}",
                        perfil,
                        base_hours,
                    )
                )
        else:
            # Keep default 3-6 templates by fase.
            activities_plan = list(templates)

        for fase_proyecto, actividad_base, perfil, base_hours in activities_plan:
            if fase_proyecto not in FASE_PROYECTO_CATALOGO:
                continue
            if perfil not in PERFILES_CATALOGO:
                continue

            times = _build_time_fields(base_hours)
            actividad = f"{actividad_base} para feature '{feature}'"
            row = {
                "feature": feature,
                "historia_usuario": historia,
                "fase_proyecto": fase_proyecto,
                "actividad": actividad,
                "perfil": perfil,
                "tiempo_probable_sr": times["tiempo_probable_sr"],
                "tiempo_probable": times["tiempo_probable"],
                "tiempo_riesgo": times["tiempo_riesgo"],
                "tiempo_probable_cr": times["tiempo_probable_cr"],
                "tiempo_optimista": times["tiempo_optimista"],
                "tiempo_pesimista": times["tiempo_pesimista"],
                "tiempo_actividad": times["tiempo_actividad"],
            }
            pert_rows.append(recompute_tiempo_actividad_row(row))

    return pert_rows


def merge_estimacion_pert_into_workbook(
    workbook_json: dict[str, Any], pert_rows: list[dict[str, str]]
) -> dict[str, Any]:
    sheets = workbook_json.get("sheets")
    if not isinstance(sheets, list):
        sheets = []

    aliases = {
        _normalize_name(ESTIMACION_PERT_SHEET_NAME),
        "estimación pert",
        "estimacion pert",
        "9. estimación pert",
        "9. estimacion pert",
    }
    pert_rows_norm = [
        recompute_tiempo_actividad_row(r) if isinstance(r, dict) else r for r in pert_rows
    ]
    new_sheet = {"name": ESTIMACION_PERT_SHEET_NAME, "rows": pert_rows_norm}

    replaced = False
    for i, sh in enumerate(sheets):
        if not isinstance(sh, dict):
            continue
        if _normalize_name(sh.get("name")) in aliases:
            sheets[i] = new_sheet
            replaced = True
            break

    if not replaced:
        sheets.append(new_sheet)

    workbook_json["sheets"] = sheets
    workbook_json["estimacion_pert"] = pert_rows_norm
    return workbook_json

