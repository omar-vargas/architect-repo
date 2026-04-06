# Manual de Usuario

Guía para usar el sistema de estimación presales desde el frontend, la API o la CLI.

## Acceso

- Frontend: http://localhost:8501 (ejecuta Streamlit antes).
- API (Swagger): http://localhost:8000/docs
- Health: http://localhost:8000/poc/health

## Configuración inicial

1. Completa `.env` en la raíz con credenciales Azure OpenAI y Azure Search.
2. Instala backend: `poetry install` o `pip install -r requirements.txt`.
3. (Opcional) Instala frontend: `cd frontend_streamlit`, crea `.venv` e instala `requirements.txt`.

## Validar conexión

- Backend: abre el navegador en http://localhost:8000/poc/health.
- Frontend: en el sidebar pulsa "Probar Conexión"; espera mensaje de éxito.

## Consultar desde el frontend (Streamlit)

1. Abre http://localhost:8501.
2. En el sidebar ajusta `Backend URL` y `Timeout` si es necesario.
3. En "Body JSON para el POST" carga o edita el ejemplo de estimación.
4. Pulsa "Ejecutar Estimación (POST)".
5. Revisa los tabs:
   - Resumen de solución y métricas.
   - Hojas Excel (descarga .xlsx).
   - JSON Raw (descarga .json).

## Consultar por API

```bash
curl -X POST http://localhost:8000/poc/estimate \
  -H "Content-Type: application/json" \
  -d @ejemplo_request.json
```

Campos recomendados en el body: `requirements_summary`, `business_objectives`, `technical_objectives`, `constraints`, `sector`, `geography`.

## Consultar por CLI

```bash
poetry run python scripts/run_estimation.py --query "Portal de salud" --id EST-2024-001 --output salida.json
```

Flags útiles: `--log-level DEBUG`, `--env-file`, `--timeout`.

## Salidas esperadas

- `project_state`: contexto, clasificación, alcance, métricas, nube, staffing, riesgos.
- `excel_variables`: pares clave-valor para Excel/EPM.
- `workbook_json`: tablas por hoja para el Excel generado.
- `audit_trail` y `confidence_scores` para trazabilidad.

## Tiempos de respuesta

- Búsqueda y armado de contexto: 1-3 s (depende del índice de Azure Search).
- Generación LLM (Azure OpenAI): 5-15 s según modelo y longitud de contexto.

## Solución de problemas

- No conecta el backend: confirma que Uvicorn está activo y la URL es correcta.
- Timeout: incrementa `REQUEST_TIMEOUT` en frontend o sube el timeout en CLI/API.
- Falta streamlit: activa el entorno virtual del frontend e instala dependencias.
- Puerto ocupado: ejecuta Streamlit en otro puerto (`--server.port 8502`).

## Preguntas frecuentes

- ¿Necesito tildes o mayúsculas exactas en el JSON? No, pero usa nombres claros en `requirements_summary` y objetivos.
- ¿Puedo probar sin frontend? Sí, vía CLI o curl al endpoint `/poc/estimate`.
- ¿Por qué tarda? El tiempo principal es del modelo LLM al procesar el contexto recuperado.

## Soporte

Guarda el JSON de entrada y salida cuando reportes un problema; ayuda a reproducirlo rápido.