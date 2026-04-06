"""
Tipos de documentos válidos para clasificación.

Define las categorías de documentos que el sistema puede identificar
durante el proceso de ingestión con clasificación LLM.
"""

from enum import Enum
from typing import List


class DocType(str, Enum):
    """Enumeración de tipos de documentos válidos."""
    
    PROPUESTA_TECNICA = "propuesta_tecnica"
    PROPUESTA_COMERCIAL = "propuesta_comercial"
    ESTIMACION_ESFUERZO = "estimacion_esfuerzo"
    ARQUITECTURA_SOLUCION = "arquitectura_solucion"
    PRESENTACION = "presentacion"
    HOJA_VIDA = "hoja_vida"
    FORMULARIO_TECNICO = "formulario_tecnico"
    DOCUMENTO_INSUMO = "documento_insumo"
    DOCUMENTO_TECNICO = "documento_tecnico"
    INFORME_TECNICO = "informe_tecnico"
    MINUTA_CONTRATO = "minuta_contrato"
    ACTA = "acta"
    COMUNICACION = "comunicacion"
    OTRO = "otro"


# Lista de tipos válidos (para validación)
DOC_TYPES: List[str] = [dt.value for dt in DocType]


# Definiciones de cada tipo (para el prompt del LLM)
DOC_TYPE_DEFINITIONS = {
    DocType.PROPUESTA_TECNICA: "Propuestas técnicas de solución, alcance, arquitectura propuesta",
    DocType.PROPUESTA_COMERCIAL: "Propuestas de precio, cotizaciones comerciales",
    DocType.ESTIMACION_ESFUERZO: "Estimaciones de esfuerzo, horas, recursos (típicamente Excel)",
    DocType.ARQUITECTURA_SOLUCION: "Diagramas de arquitectura, diseños técnicos de solución",
    DocType.PRESENTACION: "Presentaciones ejecutivas (PowerPoint, Keynote)",
    DocType.HOJA_VIDA: "Currículums vitae, hojas de vida de consultores",
    DocType.FORMULARIO_TECNICO: "Formularios de información técnica, cuestionarios",
    DocType.DOCUMENTO_INSUMO: "Documentos de soporte, hallazgos, análisis previos, mejoras",
    DocType.DOCUMENTO_TECNICO: "Documentación técnica general, manuales",
    DocType.INFORME_TECNICO: "Informes de proyecto, reportes de avance",
    DocType.MINUTA_CONTRATO: "Minutas de contratos, términos contractuales",
    DocType.ACTA: "Actas de reunión, acuerdos formales",
    DocType.COMUNICACION: "Comunicaciones oficiales, cartas, correos formales",
    DocType.OTRO: "Otros documentos no clasificables en las categorías anteriores",
}


# Utility class por tipo de documento
DOC_TYPE_UTILITY_CLASS = {
    DocType.PROPUESTA_TECNICA: "must_have",
    DocType.ESTIMACION_ESFUERZO: "must_have",
    DocType.ARQUITECTURA_SOLUCION: "must_have",
    DocType.PROPUESTA_COMERCIAL: "should_have",
    DocType.INFORME_TECNICO: "should_have",
    DocType.DOCUMENTO_TECNICO: "should_have",
    DocType.PRESENTACION: "nice_to_have",
    DocType.FORMULARIO_TECNICO: "nice_to_have",
    DocType.DOCUMENTO_INSUMO: "nice_to_have",
    DocType.HOJA_VIDA: "optional",
    DocType.MINUTA_CONTRATO: "optional",
    DocType.ACTA: "optional",
    DocType.COMUNICACION: "optional",
    DocType.OTRO: "optional",
}


def get_utility_class(doc_type: str) -> str:
    """
    Obtiene la utility_class para un doc_type dado.
    
    Args:
        doc_type: Tipo de documento
        
    Returns:
        Utility class (must_have, should_have, nice_to_have, optional)
    """
    try:
        dt = DocType(doc_type)
        return DOC_TYPE_UTILITY_CLASS.get(dt, "optional")
    except ValueError:
        return "optional"
