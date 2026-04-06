# Integración de Contexto Histórico SQL - Resumen de Implementación

## Estado Actual

Se ha implementado la infraestructura completa para integrar contexto histórico desde una base de datos SQL Azure como fuente complementaria al RAG existente.

## Archivos Creados/Modificados

### 1. Infraestructura SQL

#### `src/infrastructure/sql_client.py`
- Cliente SQL reutilizable con soporte async
- Pool de conexiones usando `pyodbc`
- Queries parametrizadas
- Manejo robusto de errores
- Usa la misma lógica de conexión que `scripts/run_sql_select.py` (que ya funciona)

#### `src/domain/models/historical_context.py`
- **`HistoricalContext`**: Modelo principal con:
  - `matched_projects`: Proyectos similares encontrados
  - `components`: Componentes técnicos
  - `effort_by_phase`: Esfuerzo por fase
  - `effort_by_role`: Esfuerzo por rol
  - `team_context`: Contexto de equipo
- **`to_prompt_context()`**: Genera texto estructurado para inyectar en prompts LLM
- **`to_summary()`**: Resumen para logging

#### `src/services/historical_sql_context_service.py`
- **Matching flexible** de proyectos:
  1. Exact match (case-insensitive)
  2. LIKE match (contiene)
  3. Fuzzy match (SequenceMatcher, threshold configurable)
- **Carga de datos relacionados** vía FK
- **Scoring de similitud** (0.0-1.0)
- **Top-K** proyectos más similares
- **Fallback robusto**: Si no hay matches, devuelve contexto vacío (no rompe flujo)

### 2. Configuración

#### `src/config/settings.py`
- Nueva clase `SQLSettings`:
  ```python
  DB_ENABLED=false  # Disabled por defecto
  DB_SERVER=serversql-coa-dev-westus-02.database.windows.net
  DB_NAME=sqldb-est-proy-dev-eastus-001
  DB_USER=omarmvmcoadb
  DB_PASSWORD=Klj?2026#SqlCoA
  DB_DRIVER=ODBC Driver 18 for SQL Server
  DB_PORT=1433
  DB_TIMEOUT=30
  ```
- Integrada en `Settings` root

#### `src/registries/sql_services_registry.py`
- Registra `SQLClient` como singleton
- Registra `HistoricalSQLContextService` como singleton
- Solo se registran si `DB_ENABLED=true`

### 3. Estado del Sistema

#### `src/domain/state/project_estimation_state.py`
- Nuevo campo: `historical_sql_context: Optional[dict[str, Any]]`
- Almacena el contexto histórico recuperado para uso en agentes

### 4. Documentación

#### `docs/SQL_CONTEXT_CONFIG.md`
- Guía de configuración de variables de entorno
- Instrucciones para habilitar/deshabilitar el servicio

#### `docs/sql_schema_report_inferred.json`
- Esquema SQL inferido basado en requisitos del usuario
- Estructura de tablas: `projects`, `components`, `effort_by_phase`, `effort_by_role`, `team_context`

### 5. Scripts de Prueba

#### `scripts/inspect_sql_schema.py`
- Inspecciona esquema SQL completo
- Genera reporte JSON con tablas, columnas, PK/FK, samples
- **PENDIENTE**: Ejecutar cuando haya acceso a la BD (actualmente timeout)

#### `scripts/test_historical_sql_context.py`
- Test end-to-end del servicio de contexto histórico
- Prueba conexión SQL
- Prueba matching de proyectos
- Genera payload de ejemplo
- **PENDIENTE**: Ejecutar cuando `DB_ENABLED=true`

## Pendiente (Paso 4 - Integración en Agente)

### 1. Modificar `solution_classification_agent.py`

Inyectar contexto histórico SQL en el prompt del LLM:

```python
# En _build_prompt()
async def _build_prompt(self, state):
    # ... código existente ...
    
    # Recuperar contexto histórico SQL
    historical_context = await self._get_historical_context(state)
    if historical_context and historical_context.found:
        historical_text = historical_context.to_prompt_context()
        # Inyectar en prompt
        user_prompt += f"\n\n{historical_text}"
        # Guardar en estado
        state.historical_sql_context = historical_context.model_dump()
    
    return system_prompt, user_prompt

async def _get_historical_context(self, state):
    """Recupera contexto histórico desde SQL."""
    try:
        # Obtener servicio desde container
        service = self.container.get(HistoricalSQLContextService)
        
        # Extraer client_name y project_name desde state
        ctx = state.project_context
        client_name = ctx.client_name if ctx else "Unknown"
        project_name = ctx.project_name if ctx else "Unknown"
        
        # Buscar proyectos similares
        historical_context = await service.get_context(
            client_name=client_name,
            project_name=project_name,
            top_k=3,
            min_similarity_threshold=0.4
        )
        
        return historical_context
    except Exception as e:
        self._logger.warning(f"Could not retrieve historical context: {e}")
        return None
```

### 2. Actualizar el prompt del LLM

Modificar `system_prompt` en `solution_classification_agent.py` para indicar:

```
...
FUENTES DE CONTEXTO:
1. Contexto RAG (Azure Search): Propuestas y documentos similares
2. Contexto Histórico SQL (opcional): Proyectos estructurados con componentes, fases, roles

Si ambos contextos están disponibles:
- Prioriza RAG para detalles específicos de arquitectura y requerimientos
- Usa SQL para enriquecer estimaciones (componentes frecuentes, roles típicos, esfuerzo promedio)
- Si hay contradicciones, prioriza RAG (más específico)

HOJAS MEJORADAS CON CONTEXTO HISTÓRICO:
- servicios: Componentes y tecnologías más frecuentes
- estimacion_funcional: Épicas y esfuerzo funcional aproximado
- estrategia_de_implementacion: Fases y secuencia basada en históricos
- plan_de_equipo: Roles, dedicaciones y composición típica
...
```

### 3. Modificar el constructor del agente

Agregar dependencia del servicio SQL (opcional):

```python
def __init__(
    self,
    llm_client,
    search_client=None,
    index_names=None,
    index_by_alias=None,
    logger=None,
    openai_settings=None,
    historical_sql_service=None,  # NUEVO (opcional)
):
    super().__init__(llm_client, search_client, index_names, index_by_alias, logger)
    self._historical_sql_service = historical_sql_service
    ...
```

### 4. Actualizar el registry del agente

En `src/registries/agents_registry.py`, pasar el servicio SQL al crear `SolutionClassificationAgent`:

```python
# Si SQL está habilitado, obtener el servicio
historical_sql_service = None
if container.settings.sql.enabled:
    try:
        historical_sql_service = container.get(HistoricalSQLContextService)
    except KeyError:
        logger.warning("HistoricalSQLContextService not registered")

# Crear agente
agent = SolutionClassificationAgent(
    llm_client=llm_client,
    search_client=search_client,
    ...
    historical_sql_service=historical_sql_service,
)
```

## Flujo de Datos Propuesto

```
1. User Input (POST /poc/estimate)
   ↓
2. ProjectContextAgent (FASE A)
   - Ejecuta RAG sobre Azure Search
   - Populate state.project_context (client_name, project_name, etc.)
   ↓
3. SolutionClassificationAgent (FASE B)
   - Lee state.project_context (client_name, project_name)
   - Llama HistoricalSQLContextService.get_context()
     ↓
     SQL Service:
     - Busca proyectos similares (exact → LIKE → fuzzy)
     - Carga components, effort_by_phase, effort_by_role, team_context
     - Devuelve HistoricalContext
   - Si found=true:
     - Genera prompt_context (texto estructurado)
     - Inyecta en LLM prompt
     - Guarda en state.historical_sql_context
   - LLM genera workbook_json enriquecido
   ↓
4. Response (JSON con workbook_json y solution_profile)
```

## Restricciones Cumplidas

✅ No rompe el flujo actual (SQL opcional)
✅ No elimina contexto RAG (complementario)
✅ Mantiene compatibilidad con modelos existentes
✅ Si no hay match SQL, el sistema funciona normalmente
✅ Logs claros en todos los pasos
✅ Usa misma configuración DB que scripts existentes

## Próximos Pasos

1. **Ejecutar `scripts/inspect_sql_schema.py`** cuando la BD esté accesible
2. **Agregar datos de prueba** a las tablas SQL (proyectos, components, etc.)
3. **Habilitar SQL** (`DB_ENABLED=true` en `.env`)
4. **Ejecutar `scripts/test_historical_sql_context.py`** para validar servicio
5. **Integrar en `solution_classification_agent.py`** (modificar `_build_prompt`)
6. **Probar endpoint** `/poc/estimate` con payload EPM
7. **Validar workbook_json** enriquecido con contexto histórico

## Notas Técnicas

- **Async/await**: Todo el flujo es asíncrono para no bloquear
- **pyodbc**: Usa la librería estándar para SQL Server
- **Pydantic**: Todos los modelos validados con Pydantic
- **DI Container**: Inyección de dependencias centralizada
- **Registry Pattern**: Servicios auto-registrados en startup
- **Fallback robusto**: Cualquier fallo en SQL no afecta el flujo principal
