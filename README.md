# Sistema de Estimacion Presales

Tu asistente inteligente para generar estimaciones presales consistentes usando LangGraph y Azure OpenAI/Search.

## 1. Introduccion

- Objetivo: generar estimaciones presales estructuradas (contexto, alcance, metricas, nube, staffing, riesgos, Excel/EPM).
- Cobertura: API FastAPI, CLI y frontend Streamlit.
- Trazabilidad: audit_trail y confidence_scores en cada seccion.

## 2. Que es?

Asistente multiagente con 8 agentes encadenados y validaciones/reintentos.
- Entradas: API, CLI, frontend.
- Salidas: JSON completo del estado y libro Excel generado.

## 3. Para que sirve?

- Reducir tiempo de elaboracion de propuestas presales.
- Normalizar entregables (JSON y Excel) y supuestos.
- Aportar trazabilidad y metricas de confianza.

## 4. Como funciona?

1. La API recibe el requerimiento y crea el estado inicial.
2. LangGraph orquesta los agentes (contexto -> clasificacion -> alcance -> estimacion -> nube -> staffing -> riesgos -> agregador Excel).
3. Se devuelve project_state, excel_variables, workbook_json, audit_trail y confidence_scores.

## 5. Acceso a la aplicacion

- API (Swagger): http://localhost:8000/docs
- Health: http://localhost:8000/poc/health
- Frontend: http://localhost:8501 (tras levantar Streamlit)

## 6. Instalacion y configuracion rapida

```bash
git clone <url-del-repositorio>
cd tool-estimacion
poetry install                # o: pip install -r requirements.txt
cp .env.example .env          # completa credenciales
```

Variables clave en .env:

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

## 7. Ejecucion

- Backend (FastAPI):

```bash
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

- Frontend (Streamlit):

```bash
cd frontend_streamlit
python -m venv .venv && .\.venv\Scripts\Activate.ps1   # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py   # http://localhost:8501
```

- CLI:

```bash
poetry run python scripts/run_estimation.py --query "Modernizacion portal de salud" --id EST-2024-001 --output salida.json
```

## 8. Requisitos del sistema

- Python 3.11+ backend, 3.9+ frontend.
- Azure OpenAI gpt-4.x y Azure Cognitive Search con indices cargados.
- PowerShell o Bash; Poetry/pip/uv para dependencias.

## 9. Estructura del proyecto

```
src/
  api/            # FastAPI (main, rutas, modelos)
  application/    # Casos de uso y servicios
  orchestration/  # GraphBuilder y wiring de agentes
  agents/         # 8 agentes de contexto a Excel
  domain/         # Estado y DTOs
  infrastructure/ # Azure OpenAI/Search, logging
scripts/          # CLI y utilidades
frontend_streamlit/ # UI Streamlit
docs/             # Manuales y notas tecnicas
tests/            # Unitarios e integracion
```

## 10. Calidad

```bash
poetry run pytest
poetry run pytest --cov=src --cov-report=html
poetry run black src/ tests/
poetry run ruff check src/ tests/
poetry run mypy src/
```

## 11. Nota de arquitectura

La arquitectura detallada (diagramas y decisiones) se documentara en docs/arquitectura.md.
