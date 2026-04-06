# Manual Tecnico - Sistema de Estimacion Presales

Version: 1.0 | Fecha: Mar 2026

Guia de arquitectura, configuracion y operacion tecnica del sistema.

## Tabla de contenidos

1. Arquitectura (alto nivel)
2. Tecnologias y versiones
3. Requisitos
4. Instalacion y configuracion
5. Modulos principales
6. Flujo de orquestacion
7. API y contrato
8. Operacion y monitoreo
9. Extension y mantenimiento

## 1. Arquitectura (alto nivel)

- Capas hexagonales: dominio y aplicación aislados de infraestructura.
- API FastAPI expone `/poc/estimate`, `/docs`, `/poc/health`.
- Orquestación en LangGraph: agentes secuenciales con validaciones y reintentos.
- Dominio en `ProjectEstimationState` y conversión a `excel_variables` y `workbook_json`.
- Infraestructura: adaptadores Azure OpenAI y Azure Cognitive Search.
- Frontend Streamlit consume `/poc/estimate` y presenta JSON/Excel.

*(Esta sección se moverá a un archivo dedicado de arquitectura para más detalle.)*

## 2. Tecnologías y versiones

- Python 3.11+ (backend), 3.9+ (frontend).
- FastAPI + Uvicorn.
- LangGraph para orquestación multiagente.
- Pydantic para modelos y validación.
- Azure OpenAI (gpt-4.x) y Azure Cognitive Search.
- Streamlit para UI.
- Poetry / pip / uv para dependencias.

## 3. Requisitos

- Azure OpenAI: API key, endpoint, deployment gpt-4.x, version 2024-02-15-preview.
- Azure Search: endpoint, api key, índice con documentos e indexación semántica.
- Sistema operativo con PowerShell o Bash.

## 4. Instalación y configuración

```bash
git clone <url-del-repositorio>
cd tool-estimacion
poetry install                # o: pip install -r requirements.txt
cp .env.example .env
```

Variables clave en `.env`:

```bash
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_ENDPOINT=...
AZURE_OPENAI_DEPLOYMENT=gpt-4-turbo
AZURE_OPENAI_API_VERSION=2024-02-15-preview
AZURE_SEARCH_ENDPOINT=...
AZURE_SEARCH_API_KEY=...
AZURE_SEARCH_INDEX_NAME=...
AZURE_SEARCH_SEMANTIC_CONFIG_NAME=default
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002
AZURE_OPENAI_EMBEDDING_API_VERSION=2023-05-15
LOG_LEVEL=INFO
# Opcional por agente (JSON):
# AZURE_SEARCH_AGENT_INDICES={"project_context":["contratos_historicos","pliegos"],"functional_scope":"pliegos"}
```

Arranque local:

```bash
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

Frontend opcional:

```bash
cd frontend_streamlit
python -m venv .venv && .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py   # http://localhost:8501
```

## 5. Módulos principales

- `src/api/`: FastAPI (main, rutas, modelos de request/response).
- `src/application/`: casos de uso y `EstimationService`.
- `src/orchestration/`: `GraphBuilder` y wiring de agentes.
- `src/agents/`: agentes de contexto, clasificación, alcance, estimación, nube, staffing, riesgos, agregador Excel.
- `src/domain/`: estado `ProjectEstimationState`, DTOs y conversión a Excel.
- `src/infrastructure/`: Azure OpenAI/Search, logging, utilidades.
- `scripts/`: CLI para estimar, ingestión y diagnósticos.

## 6. Flujo de orquestación

1. POST `/poc/estimate` valida `EstimationRequest`.
2. `EstimationService` arma el grafo y el estado inicial.
3. LangGraph ejecuta agentes con validaciones y posibles reintentos.
4. Se devuelve `EstimationResponse` con `project_state`, `excel_variables`, `workbook_json`, `audit_trail`, `confidence_scores`.

## 7. API y contrato

- Endpoint: `POST /poc/estimate`
- Body recomendado:

```json
{
  "requirements_summary": "Portal de salud para citas y telemedicina",
  "business_objectives": ["Reducir tiempos de espera", "Digitalizar citas"],
  "technical_objectives": ["Integración con HIS", "App móvil"],
  "constraints": ["Cumplir HL7/FHIR"],
  "sector": "salud",
  "geography": "LATAM"
}
```

- Respuesta (fragmento):

```json
{
  "success": true,
  "estimation_id": "EST-2024-001",
  "overall_confidence": 0.82,
  "project_state": { ... },
  "excel_variables": { "total_effort_hours": 8000, "peak_team_size": 12 },
  "workbook_json": { "sheets": [ { "name": "Resumen", "rows": [] } ] },
  "audit_trail": [],
  "confidence_scores": {}
}
```

## 8. Operación y monitoreo

- Logging estructurado y `audit_trail` en el estado.
- `confidence_scores` por sección y global para seguimiento de calidad.
- Agentes stateless permiten escalar con múltiples réplicas.
- Ajustar timeouts según latencia de Azure OpenAI/Search.

## 9. Extensión y mantenimiento

- Nuevo agente: crear clase en `src/agents/`, implementar validación, prompt, parsing y actualización de estado, registrar en `graph_builder.py`.
- Nuevos índices o dominios: actualizar `AZURE_SEARCH_AGENT_INDICES` y plantillas.
- Mantenimiento: lint (`ruff`), formato (`black`), tipos (`mypy`), pruebas (`pytest`).

## Próximo: arquitectura detallada

La arquitectura completa (diagramas y decisiones) se moverá a `docs/arquitectura.md` para mantener este manual enfocado en operación.