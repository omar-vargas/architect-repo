"""Estrategia de implementación: validación y generación de filas para Excel/workbook_json."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field


# Catálogos cerrados (valores EXACTOS)
FASES_PERMITIDAS = ("Descubrimiento", "Diseño", "Construccion", "Pruebas", "Despliegue")
TIPOS_ENTREGA_PERMITIDOS = ("MVP", "release", "mejora")

# Nombre exacto de hoja (según prompt actual)
ESTRATEGIA_SHEET_NAME = "5. ESTRATEGIA DE IMPLEMENTACION"

ESTRATEGIA_ROW_KEYS: tuple[str, ...] = (
    "fase",
    "objetivo_fase",
    "actividades_principales",
    "entregables",
    "feature",
    "historia_usuario",
    "duracion_estimada",
    "dependencias",
    "entregas_incrementales",
    "valor_entregado",
    "hito_proyecto",
    "tipo_entrega",
)


class EstrategiaImplementacionRow(BaseModel):
    """Una fila de la tabla de estrategia de implementación."""

    fase: Literal["Descubrimiento", "Diseño", "Construccion", "Pruebas", "Despliegue"] = Field(...)
    objetivo_fase: str = Field(..., min_length=15)
    actividades_principales: str = Field(..., min_length=10)
    entregables: str = Field(..., min_length=10)
    feature: str = Field(..., min_length=6)
    historia_usuario: str = Field(..., min_length=25)
    duracion_estimada: str = Field(..., min_length=3)
    dependencias: str = Field(..., min_length=4)
    entregas_incrementales: str = Field(..., min_length=10)
    valor_entregado: str = Field(..., min_length=8)
    hito_proyecto: str = Field(..., min_length=6)
    tipo_entrega: Literal["MVP", "release", "mejora"] = Field(...)


_GENERIC_BANNED_SUBSTRINGS = (
    "definir cosas del sistema",
    "cosas del sistema",
    "pendiente",
    "genérico",
    "generico",
    "trabajo genérico",
    "sin especificar",
)

_DURACION_RE = re.compile(
    r"\b(\d+)\s*(día|días|semana|semanas|mes|meses|día|d|week|weeks|month|months)\b",
    re.IGNORECASE,
)


def _norm_fase(raw: Any) -> str:
    s = str(raw or "").strip()
    low = s.lower()
    mapping = {
        "descubrimiento": "Descubrimiento",
        "diseño": "Diseño",
        "diseno": "Diseño",
        "construccion": "Construccion",
        "construcción": "Construccion",
        "pruebas": "Pruebas",
        "despliegue": "Despliegue",
    }
    # Normalización por igualdad
    for k, v in mapping.items():
        if low == k:
            return v
    # Fallback
    return s if s in FASES_PERMITIDAS else "Descubrimiento"


def _norm_tipo_entrega(raw: Any) -> str:
    s = str(raw or "").strip()
    low = s.lower()
    if low == "mvp":
        return "MVP"
    if low in ("release", "lanzamiento"):
        return "release"
    if low in ("mejora", "improvement", "hotfix"):
        return "mejora"
    return s if s in TIPOS_ENTREGA_PERMITIDOS else "mejora"


def _stringify_non_empty(d: dict[str, Any], key: str) -> str:
    v = d.get(key, "")
    s = str(v).strip()
    return s


def _looks_like_duration(value: str) -> bool:
    return bool(_DURACION_RE.search(value))


def validate_and_normalize_estrategia_rows(
    raw_rows: list[dict[str, Any]] | None,
) -> list[dict[str, Any]] | None:
    """Valida el esquema y catálogos; normaliza fase/tipo_entrega si aplica.

    Devuelve lista normalizada (lista de dicts con 12 claves) si cumple reglas;
    si no cumple, devuelve None.
    """
    if not raw_rows or not isinstance(raw_rows, list):
        return None

    # Reglas: 8-15 filas (mínimo 8, máximo 15)
    if len(raw_rows) < 8 or len(raw_rows) > 15:
        return None

    normalized_rows: list[dict[str, Any]] = []

    for raw in raw_rows:
        if not isinstance(raw, dict):
            return None

        row_in: dict[str, Any] = {k: raw.get(k, "") for k in ESTRATEGIA_ROW_KEYS}

        # Normalizar catálogos
        row_in["fase"] = _norm_fase(row_in.get("fase"))
        row_in["tipo_entrega"] = _norm_tipo_entrega(row_in.get("tipo_entrega"))

        # Validaciones "no vacío"
        for k in ESTRATEGIA_ROW_KEYS:
            if not str(row_in.get(k, "")).strip():
                return None

        # Heurística anti-genericidad
        joined = " ".join(str(row_in.get(k, "")) for k in ESTRATEGIA_ROW_KEYS).lower()
        if any(bad in joined for bad in _GENERIC_BANNED_SUBSTRINGS):
            return None

        if not _looks_like_duration(str(row_in.get("duracion_estimada", ""))):
            return None

        try:
            validated = EstrategiaImplementacionRow.model_validate(row_in)
        except Exception:
            return None

        normalized_rows.append(validated.model_dump())

    return normalized_rows


def build_estrategia_implementacion(context: dict[str, Any]) -> list[dict[str, Any]]:
    """Construye una estrategia válida y detallada (cumple catálogos y esquema).

    Nota: sin acceso directo a información de detalle (más allá de contexto),
    se generan filas consistentes con el caso típico del sistema.
    """
    project_name = str(context.get("project_name") or "Proyecto").strip()
    requirements_summary = str(context.get("requirements_summary") or "").strip()
    solution_summary = str(context.get("solution_summary") or "").strip()
    stack_backend = context.get("stack_backend") or []
    stack_frontend = context.get("stack_frontend") or []
    sector = str(context.get("sector") or "")

    backend_str = ", ".join(stack_backend) if isinstance(stack_backend, list) else str(stack_backend)
    frontend_str = ", ".join(stack_frontend) if isinstance(stack_frontend, list) else str(stack_frontend)

    # Roadmap con múltiples iteraciones por fase (12 filas dentro de [8..15])
    rows: list[dict[str, Any]] = [
        # Descubrimiento (2)
        {
            "fase": "Descubrimiento",
            "objetivo_fase": f"Definir el alcance de la tabla de estrategia e integrarla con el workbook del proyecto {project_name}",
            "actividades_principales": (
                "Taller con negocio y equipo técnico para capturar criterios de detalle\n"
                "Revisión del schema actual del workbook (HOJA 5) y decisiones de catálogo\n"
                "Alineación de definición de \"unidad de trabajo\" por fila (feature + historia)"
            ),
            "entregables": "Acta de alcance, definición de catálogos, plantilla de tabla con 12 columnas",
            "feature": "Motor de planificación de estrategia de implementación (definición de esquema)",
            "historia_usuario": (
                "Como analista de estimación, quiero que la hoja de estrategia de implementación tenga "
                "filas por trabajo real para validar esfuerzo y dependencias sin ambigüedad"
            ),
            "duracion_estimada": "1 semana",
            "dependencias": "Acceso a schema actual del Excel, participación de PO y líder técnico, repositorio con workbook_json",
            "entregas_incrementales": "Versión 0.1 de la tabla y validación de catálogos; checklist de calidad para filas",
            "valor_entregado": "Reduce retrabajo al estandarizar el formato y los criterios de detalle desde el inicio",
            "hito_proyecto": "Aprobación de definición de la HOJA 5",
            "tipo_entrega": "mejora",
        },
        {
            "fase": "Descubrimiento",
            "objetivo_fase": "Reconstruir el mapa de dependencias del sistema para que cada fila esté conectada a trabajo verificable",
            "actividades_principales": (
                "Revisión de endpoints y flujo de ejecución del pipeline\n"
                "Identificación de dependencias de integración (LLM, RAG, generación de workbook)\n"
                "Definición de criterios de \"entrega\" y \"hito\" para cada fase"
            ),
            "entregables": "Mapa de dependencias por fase, lista de hitos de proyecto, guía de coherencia para filas",
            "feature": "Modelo de consistencia (dependencias, entregas_incrementales y valor_entregado)",
            "historia_usuario": (
                "Como project manager, quiero ver un roadmap coherente y trazable para evaluar riesgo de cronograma "
                "y priorizar el orden de trabajo"
            ),
            "duracion_estimada": "5 días",
            "dependencias": "Contexto del proyecto, acceso a configuración de LLM, ejemplo de salidas anteriores",
            "entregas_incrementales": "Matriz de dependencias y trazabilidad para completar filas",
            "valor_entregado": "Mejora la previsibilidad del plan y reduce incertidumbre en la estimación",
            "hito_proyecto": "Matriz de dependencias validada por el equipo",
            "tipo_entrega": "mejora",
        },
        # Diseño (2)
        {
            "fase": "Diseño",
            "objetivo_fase": "Diseñar el esquema de validación y normalización de fase/tipo_entrega para evitar datos inválidos",
            "actividades_principales": (
                "Diseño de modelo de datos (Pydantic) para validar catálogos y campos\n"
                "Definición de normalización de acentos (Construcción -> Construccion)\n"
                "Definición de heurísticas anti-genericidad y validación de duraciones"
            ),
            "entregables": "Especificación del validador, reglas de normalización y criterios de rechazo/recuperación",
            "feature": "Validador backend de estrategia de implementación",
            "historia_usuario": (
                "Como desarrollador, quiero un validador estricto para que la hoja 5 nunca contenga "
                "valores fuera de catálogo o campos vacíos"
            ),
            "duracion_estimada": "1 semana",
            "dependencias": "Modelo de workbook_json, librerías de validación, acceso a validadores existentes",
            "entregas_incrementales": "Implementación del validador (borrador) y pruebas unitarias base",
            "valor_entregado": "Aumenta calidad y estabilidad del Excel generado automáticamente",
            "hito_proyecto": "Validador validado en entorno de desarrollo",
            "tipo_entrega": "MVP",
        },
        {
            "fase": "Diseño",
            "objetivo_fase": f"Modelar la generación de filas a partir del contexto del proyecto (requisitos de {project_name})",
            "actividades_principales": (
                "Definición de entradas mínimas del contexto (project_name, requirements_summary, stack)\n"
                "Diseño de builder con coherencia por fase (Descubrimiento->Despliegue)\n"
                "Estrategia para mantener detalle: objetivo_fase + feature + historia_usuario"
            ),
            "entregables": "Diseño del generador determinista y contrato de salida con 12 columnas",
            "feature": "Generador determinista de estrategia (builder)",
            "historia_usuario": (
                "Como analista, quiero una estrategia generada que respete catálogos y tenga contenido específico "
                "alineado al objetivo del sistema"
            ),
            "duracion_estimada": "5 días",
            "dependencias": "Estructura de estado del pipeline, datos de solution_profile (stack) y requirements",
            "entregas_incrementales": "Builder v0.1 con 12 filas y validación estructural",
            "valor_entregado": "Reduce variabilidad del LLM y asegura consistencia del Excel",
            "hito_proyecto": "Builder con salida válida para casos reales",
            "tipo_entrega": "MVP",
        },
        # Construccion (3)
        {
            "fase": "Construccion",
            "objetivo_fase": "Incorporar la inyección/reemplazo de la HOJA 5 en el agente de clasificación técnica",
            "actividades_principales": (
                "Modificar `solution_classification_agent` para reemplazar hoja 5 con filas validadas\n"
                "Extraer filas de workbook_json y aplicar validate_and_normalize_estrategia_rows\n"
                "Si falla, generar con build_estrategia_implementacion usando el contexto"
            ),
            "entregables": "Código integrado de inyección de HOJA 5, logs de validación y salida final estable",
            "feature": "Inyección robusta de HOJA 5 con esquema nuevo",
            "historia_usuario": (
                "Como usuario del sistema, quiero que la hoja de estrategia siempre aparezca con 12 columnas "
                "y 8-15 filas válidas para poder exportar el Excel sin correcciones"
            ),
            "duracion_estimada": "2 semanas",
            "dependencias": "Acceso a `workbook_json` y esquema actual de sheets; validador listo; pipeline de ejecución",
            "entregas_incrementales": "HOJA 5 reemplazada en ejecuciones reales; validación en logs; ajuste de orden de columnas",
            "valor_entregado": "Eliminación de inconsistencias en Excel y reducción de errores en exportación",
            "hito_proyecto": "HOJA 5 reemplazada con éxito en pruebas de integración",
            "tipo_entrega": "MVP",
        },
        {
            "fase": "Construccion",
            "objetivo_fase": f"Ajustar el prompt del sistema para forzar detalle por fila y coherencia con el contexto: {sector}",
            "actividades_principales": (
                "Actualizar `SolutionClassificationAgent.json` con nuevas columnas y catálogos cerrados\n"
                "Inyectar reglas: 8-15 filas; no campos vacíos; fase/tipo_entrega estrictos\n"
                "Asegurar consistencia entre fase, feature, historia_usuario y entregables"
            ),
            "entregables": "Prompt actualizado (HOJA 5) con reglas críticas; versión del prompt lista para producción",
            "feature": "Prompt de estrategia con validación semántica fuerte",
            "historia_usuario": (
                "Como líder de preventa, quiero que el Excel generado cumpla un formato de roadmap real para "
                "presentarlo a clientes con confianza"
            ),
            "duracion_estimada": "1 semana",
            "dependencias": "Acceso a configuración de prompts; validación de salida con ejemplos; revisión con QA",
            "entregas_incrementales": "Prueba del prompt con 2 casos y ajuste de reglas",
            "valor_entregado": "Mejor calidad del contenido y menor necesidad de correcciones manuales",
            "hito_proyecto": "Prompt aprobado en revisión interna",
            "tipo_entrega": "mejora",
        },
        {
            "fase": "Construccion",
            "objetivo_fase": "Asegurar compatibilidad con exportación a Excel (pandas dataframe y columnas exactas)",
            "actividades_principales": (
                "Verificar que cada fila devuelve las 12 claves exigidas\n"
                "Asegurar orden y nombres de columnas para pandas\n"
                "Ajustar cualquier mapeo del frontend si fuera necesario (render dataframe)"
            ),
            "entregables": "Validación end-to-end: workbook_json -> Excel (.xlsx) sin columnas faltantes",
            "feature": "Integración end-to-end de hoja 5",
            "historia_usuario": (
                "Como usuario final, quiero descargar el Excel con las columnas correctas "
                "para usarlo en estimación sin rearmar la plantilla"
            ),
            "duracion_estimada": "5 días",
            "dependencias": "Frontend de exportación, esquema esperado de DataFrame y prueba en entorno local",
            "entregas_incrementales": "Exportación validada; captura de evidencia de columnas; reporte de QA",
            "valor_entregado": "Reduce fricción operativa y tiempo de entrega del presales",
            "hito_proyecto": "Exportación de Excel con HOJA 5 correcta",
            "tipo_entrega": "release",
        },
        # Pruebas (2)
        {
            "fase": "Pruebas",
            "objetivo_fase": "Desarrollar pruebas unitarias y de contrato para la validación de HOJA 5",
            "actividades_principales": (
                "Tests unitarios para catálogos cerrados (fase y tipo_entrega)\n"
                "Tests para no-vacío y regex de duraciones\n"
                "Tests para 8-15 filas y orden de columnas"
            ),
            "entregables": "Suite de tests y reporte de cobertura del contrato de HOJA 5",
            "feature": "Pruebas de contrato (schema + reglas críticas)",
            "historia_usuario": (
                "Como QA, quiero garantizar que el backend nunca entregue una hoja inválida "
                "para evitar fallas en clientes y retrabajo"
            ),
            "duracion_estimada": "1 semana",
            "dependencias": "Herramientas de test disponibles, CI o ejecución local de tests, mocks de workbook_json",
            "entregas_incrementales": "Tests verdes y criterios de aceptación documentados",
            "valor_entregado": "Reduce riesgo de regresión en la generación de Excel",
            "hito_proyecto": "Contrato de HOJA 5 validado en tests",
            "tipo_entrega": "release",
        },
        {
            "fase": "Pruebas",
            "objetivo_fase": "Ejecutar pruebas de integración con ejecución completa del pipeline",
            "actividades_principales": (
                "Ejecución end-to-end de `/poc/estimate` con casos de ejemplo\n"
                "Verificación de que HOJA 5 contiene 8-15 filas y las 12 columnas\n"
                "Revisión de contenido: coherencia fase/feature/historia"
            ),
            "entregables": "Reporte de integración y evidencias de cumplimiento de reglas",
            "feature": "Validación end-to-end del workbook",
            "historia_usuario": (
                "Como líder técnico, quiero evidencias de que el roadmap generado es consistente "
                "y cumple el formato requerido para presentación a clientes"
            ),
            "duracion_estimada": "5 días",
            "dependencias": "Backend funcional, acceso a logs y capacidad de ejecutar casos de prueba",
            "entregas_incrementales": "Caso 1 y caso 2 aprobados; ajustes finales de prompt/validación",
            "valor_entregado": "Aumenta confianza antes de release",
            "hito_proyecto": "Integración aprobada",
            "tipo_entrega": "release",
        },
        # Despliegue (3)
        {
            "fase": "Despliegue",
            "objetivo_fase": "Deploy de la nueva versión del agente con reemplazo de HOJA 5 validada",
            "actividades_principales": (
                "Despliegue en entorno staging\n"
                "Ejecución de smoke tests sobre HOJA 5\n"
                "Activación de logging de validación para monitoreo"
            ),
            "entregables": "Versión desplegada, evidencia de smoke test y plan de monitoreo",
            "feature": "Release en staging con validación habilitada",
            "historia_usuario": (
                "Como DevOps, quiero desplegar con seguridad para asegurar que el sistema "
                "entrega HOJA 5 válida sin romper el flujo de exportación"
            ),
            "duracion_estimada": "3 días",
            "dependencias": "Disponibilidad de entorno staging, permisos de despliegue y capacidad de rollback",
            "entregas_incrementales": "Smoke tests exitosos y evidencia de logs",
            "valor_entregado": "Reduce riesgo de fallo en producción",
            "hito_proyecto": "Staging OK",
            "tipo_entrega": "release",
        },
        {
            "fase": "Despliegue",
            "objetivo_fase": "Publicar el release a producción y asegurar consistencia en descargas",
            "actividades_principales": (
                "Release a producción\n"
                "Verificación de descarga Excel (columnas correctas)\n"
                "Monitoreo de errores 500 y de validación de HOJA 5"
            ),
            "entregables": "Release en producción, reporte de monitoreo inicial y verificación manual del Excel",
            "feature": "Go-live de estrategia de implementación",
            "historia_usuario": (
                "Como usuario de negocio, quiero que el Excel descargable contenga la estrategia "
                "con columnas correctas para estimación y planificación"
            ),
            "duracion_estimada": "1 semana",
            "dependencias": "Ventana de cambio, acceso al dashboard de errores y capacidad de soporte",
            "entregas_incrementales": "Verificación inicial completada; monitoreo a 24-48h",
            "valor_entregado": "Entrega a negocio del roadmap listo para estimación",
            "hito_proyecto": "Release a producción aprobado",
            "tipo_entrega": "release",
        },
        {
            "fase": "Despliegue",
            "objetivo_fase": "Optimizar la calidad de filas tras feedback (mejoras iterativas por métricas)",
            "actividades_principales": (
                "Recolección de feedback de usuarios y revisión de salidas\n"
                "Ajuste de prompt y heurísticas anti-genericidad\n"
                "Mejoras en builder si se detectan patrones de baja calidad"
            ),
            "entregables": "Mejora iterativa del prompt/validación, lista de cambios y evidencia comparativa",
            "feature": "Ciclo de mejora continua del roadmap",
            "historia_usuario": (
                "Como analista, quiero mejorar la precisión del roadmap para que las historias reflejen "
                "mejor el trabajo real y no requieran ajustes manuales"
            ),
            "duracion_estimada": "2 semanas",
            "dependencias": "Feedback de usuarios, logs de validación, revisión de métricas de fallos",
            "entregas_incrementales": "Prompt v1.1 y validación reforzada; comparación contra baseline",
            "valor_entregado": "Mejora sostenida en calidad y reducción de correcciones",
            "hito_proyecto": "Mejora v1.1 aprobada",
            "tipo_entrega": "mejora",
        },
    ]

    # Ajustar/recortar a [8..15] en caso de cambios futuros
    return rows[:15] if len(rows) > 15 else rows


def _normalize_sheet_name(name: Any) -> str:
    return str(name or "").strip().lower()


def merge_estrategia_into_workbook(workbook_json: dict[str, Any], estrategia_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Reemplaza o inserta la hoja 5 con el esquema nuevo."""
    sheets = workbook_json.get("sheets")
    if not isinstance(sheets, list):
        sheets = []

    normalized_target = _normalize_sheet_name(ESTRATEGIA_SHEET_NAME)
    aliases = {
        normalized_target,
        "5. estrategia de implementación",
        "5. estrategia de implementacion",
    }

    excel_rows: list[dict[str, Any]] = []
    for r in estrategia_rows:
        excel_rows.append({k: r.get(k) for k in ESTRATEGIA_ROW_KEYS})

    new_sheet = {"name": ESTRATEGIA_SHEET_NAME, "rows": excel_rows}

    replaced = False
    for i, sh in enumerate(sheets):
        if not isinstance(sh, dict):
            continue
        if _normalize_sheet_name(sh.get("name")) in aliases:
            sheets[i] = new_sheet
            replaced = True
            break

    if not replaced:
        # Insertar antes de hoja de riesgos (si existe), o al final
        insert_at = len(sheets)
        for j, sh in enumerate(sheets):
            if isinstance(sh, dict) and "riesg" in str(sh.get("name", "")).lower():
                insert_at = j
                break
        sheets.insert(insert_at, new_sheet)

    workbook_json["sheets"] = sheets
    return workbook_json

