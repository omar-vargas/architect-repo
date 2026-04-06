"""Catálogos y presupuestos para SolutionClassificationAgent (FASE B y hojas de valor)."""

# Doc type budget for balanced selection (total target: 12 chunks)
DOC_TYPE_BUDGET = {
    "pliego_condiciones": 4,
    "anexo_tecnico": 3,
    "minuta_contrato": 2,
    "informe": 1,
    "acta": 1,
    "evaluacion": 1,
    "adenda": 1,
    "otro": 1,
}

DOC_TYPE_PRIORITY = [
    "anexo_tecnico",
    "informe",
    "pliego_condiciones",
    "minuta_contrato",
    "evaluacion",
    "adenda",
    "acta",
    "otro",
]

UTILITY_PRIORITY = {
    "must_have": 3,
    "should_have": 2,
    "could_have": 1,
    "unknown": 0,
}

VALUE_GENERATION_CATEGORIES = [
    "Innovación",
    "Transformación Operativa",
    "Inteligencia basada en datos",
    "Experiencia de usuario",
    "Sostenibilidad y responsabilidad",
]

VALUE_GENERATION_ATTRIBUTES = [
    "Desarrollo de nuevos productos o servicios digitales",
    "Incorporación de tecnologías emergentes",
    "Creación de nuevas capacidades digitales",
    "Implementación de plataformas digitales",
]

VALUE_GENERATION_KPIS = [
    "Número de nuevos productos digitales lanzados",
    "% procesos soportados por tecnologías emergentes",
    "Nivel de madurez digital",
    "Número de procesos soportados por la plataforma",
]

VALUE_GENERATION_CATEGORY_KEYWORDS = {
    "Innovación": [
        "innovacion",
        "innovación",
        "nuevo servicio",
        "nuevos servicios",
        "nuevos productos",
        "capacidad digital",
        "tecnologia emergente",
        "tecnologías emergentes",
    ],
    "Transformación Operativa": [
        "automatizacion",
        "automatización",
        "digitalizacion",
        "digitalización",
        "integracion",
        "integración",
        "plataforma",
        "proceso",
        "workflow",
        "orquestacion",
        "erp",
        "rpa",
    ],
    "Inteligencia basada en datos": [
        "inteligencia artificial",
        "ai",
        "analitica",
        "analítica",
        "dashboard",
        "bi",
        "datos",
        "data",
        "modelo",
        "predic",
        "machine learning",
        "ml",
    ],
    "Experiencia de usuario": [
        "ux",
        "experiencia de usuario",
        "autoservicio",
        "canal",
        "interaccion",
        "interacción",
        "portal",
        "aplicacion",
        "app",
        "cliente",
        "journey",
    ],
    "Sostenibilidad y responsabilidad": [
        "sostenibilidad",
        "sostenible",
        "responsabilidad",
        "cumplimiento",
        "compliance",
        "gobierno",
        "legal",
        "esg",
        "eficiencia",
        "impacto",
    ],
}

DEFAULT_VALUE_GENERATION_MAPPING = {
    "Innovación": (
        "Incorporación de tecnologías emergentes",
        "Nivel de madurez digital",
    ),
    "Transformación Operativa": (
        "Implementación de plataformas digitales",
        "Número de procesos soportados por la plataforma",
    ),
    "Inteligencia basada en datos": (
        "Creación de nuevas capacidades digitales",
        "Nivel de madurez digital",
    ),
    "Experiencia de usuario": (
        "Desarrollo de nuevos productos o servicios digitales",
        "Número de nuevos productos digitales lanzados",
    ),
    "Sostenibilidad y responsabilidad": (
        "Incorporación de tecnologías emergentes",
        "% procesos soportados por tecnologías emergentes",
    ),
}

CAPTURE_VALUE_CATEGORIES = [
    "Monetización",
    "Expansión de mercado",
    "Optimización financiera",
    "Fidelización del cliente",
    "Gestión del riesgo",
]

CAPTURE_VALUE_OPTIONS = [
    "Generación de nuevos ingresos",
    "Incremento en ventas",
    "Nuevos modelos de monetización",
    "Cross-selling o upselling",
]

CAPTURE_VALUE_KPIS = [
    "Ingresos generados por la solución",
    "% incremento de ventas",
    "Número de nuevos modelos de ingreso",
    "% incremento ventas cruzadas",
]

CAPTURE_VALUE_CATEGORY_KEYWORDS = {
    "Monetización": [
        "monetizacion",
        "monetización",
        "ingreso",
        "revenue",
        "pricing",
        "cobro",
        "suscripcion",
        "suscripción",
    ],
    "Expansión de mercado": [
        "expansion",
        "expansión",
        "mercado",
        "segmento",
        "nuevos clientes",
        "cobertura",
        "crecimiento comercial",
    ],
    "Optimización financiera": [
        "eficiencia financiera",
        "costos",
        "costo",
        "rentabilidad",
        "margen",
        "roi",
        "retorno",
    ],
    "Fidelización del cliente": [
        "fidelizacion",
        "fidelización",
        "retencion",
        "retención",
        "cross-selling",
        "upselling",
        "lealtad",
        "churn",
    ],
    "Gestión del riesgo": [
        "riesgo",
        "fraude",
        "cumplimiento",
        "compliance",
        "seguridad",
        "continuidad",
        "control",
        "gobierno",
    ],
}

DEFAULT_CAPTURE_VALUE_MAPPING = {
    "Monetización": (
        "Nuevos modelos de monetización",
        "Número de nuevos modelos de ingreso",
    ),
    "Expansión de mercado": (
        "Incremento en ventas",
        "% incremento de ventas",
    ),
    "Optimización financiera": (
        "Generación de nuevos ingresos",
        "Ingresos generados por la solución",
    ),
    "Fidelización del cliente": (
        "Cross-selling o upselling",
        "% incremento ventas cruzadas",
    ),
    "Gestión del riesgo": (
        "Generación de nuevos ingresos",
        "Ingresos generados por la solución",
    ),
}
