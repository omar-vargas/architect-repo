# Manual de Arquitectura

## 1. Propósito del sistema

Este proyecto implementa un sistema multi-agente para estimación presales de proyectos de software.  
Su objetivo es transformar entrada de negocio/técnica (texto libre o campos estructurados) en un estado de estimación completo con:

- Perfil de solución.
- Alcance funcional.
- Métricas de esfuerzo.
- Arquitectura cloud.
- Plan de staffing.
- Perfil de riesgos.
- Estructura `workbook_json` para salida tipo Excel.

La ejecución principal está orquestada con **LangGraph** y un estado compartido.

### 1.1 Ámbito canónico: solo el flujo LangGraph

Para evolución y refactor, la **fuente de verdad** del producto es:

- Construcción del grafo: `src/orchestration/graph_builder.py` (`build_estimation_graph`).
- Estado del grafo: `src/orchestration/graph_state.py` (`GraphState`).
- Nodos y envoltorio de agentes: `src/orchestration/nodes.py`.
- Validaciones de paso: `src/orchestration/validators.py`.
- Entrada HTTP que ejecuta el grafo: `POST /poc/estimate` en `src/api/routes/poc_estimation.py`.

Otros entrypoints (p. ej. `EstimationService` en `src/application/services/estimation_service.py` o `EstimationFlow` en `src/services/estimation_flow.py`) pueden coexistir para CLI u otros experimentos, pero **no son el objetivo prioritario** de alineación arquitectónica mientras se concentre el trabajo en el camino LangGraph.

---

## 2. Arquitectura por capas

```mermaid
flowchart TB
    API["API (FastAPI)\nsrc/api"] --> ORQ["Orquestación (LangGraph)\nsrc/orchestration"]
    APP["Aplicación (use cases)\nsrc/application\n(otros entrypoints)"] -.-> ORQ

    ORQ --> AG["Agentes\nsrc/agents"]
    AG --> DOM["Dominio (estado + modelos)\nsrc/domain"]
    AG --> INF["Infraestructura\nsrc/infrastructure"]

    INF --> AZURE["Azure OpenAI / Azure Search / SQL / Retail Prices"]
    DOM --> CORE["Core (interfaces, excepciones, DI)\nsrc/core"]
```

### Capas y responsabilidades

- `src/api`: contratos HTTP (request/response), rutas y arranque FastAPI.
- `src/application`: servicios de aplicación; **fuera del foco LangGraph** salvo que unifiquen la misma invocación al grafo.
- `src/orchestration`: grafo de ejecución, nodos, validaciones y ruteo.
- `src/agents`: agentes especializados con patrón uniforme de ejecución.
- `src/domain`: modelos Pydantic de estado y entidades de negocio.
- `src/infrastructure`: adaptadores externos (LLM, Search, SQL, pricing, tracing, logging).
- `src/core`: contratos base, excepciones, contenedor DI y sistema de registro de servicios.

---

## 3. Estado compartido (núcleo del diseño)

El contrato central es `ProjectEstimationState`. Los agentes no se llaman entre sí de forma directa; se coordinan mediante lectura/escritura sobre este estado.

Secciones principales del estado:

- `project_context`
- `solution_profile`
- `functional_scope`
- `estimation_metrics`
- `cloud_architecture`
- `staffing_plan`
- `risk_profile`
- `workbook_json`
- `recommendation_bundle`
- `historical_sql_context`
- `curated_context` (chunks curados de FASE B)
- metadata: `audit_trail`, `confidence_scores`, `estimation_id`, `project_query`, etc.

---

## 4. Inyección de dependencias y registro

El sistema usa un contenedor IoC (`DIContainer`) con lifetimes:

- `SINGLETON`
- `TRANSIENT`
- `SCOPED`

Los registries se descubren automáticamente por convención (`src/registries`) y ejecutan métodos decorados con `@register_service`.

### Flujo de inicialización

1. FastAPI entra en `lifespan`.
2. Se llama `get_container()`.
3. `RegistryManager.create_registry(...)` descubre e instancia registries.
4. `AgentsRegistry` construye y registra `AgentRegistry` con todos los agentes.

---

## 5. Orquestación principal con LangGraph

La ruta principal `/poc/estimate` usa `build_estimation_graph(...)` para compilar y ejecutar el flujo.

### Grafo de ejecución (actual)

```mermaid
flowchart LR
    START([START]) --> INIT[initialize]
    INIT --> PC[process_context]
    PC --> VC[validate_context]

    VC -->|pass| SC[solution_classification]
    VC -->|retry <= max| PC

    SC --> PR[pattern_recommendation]
    PR --> FS[functional_scope]
    FS --> PE[parametric_estimation]
    PE --> CA[cloud_architecture]
    CA --> ST[staffing]
    ST --> RA[risk_analysis]
    RA --> VA[validate_all]
    VA --> EA[excel_aggregator]
    EA --> FIN[finalize]
    FIN --> END([END])
```

### Comportamiento de validación/retry

- `validate_context` puede reintentar `process_context` hasta el máximo.
- `validate_all` no bloquea salida final indefinidamente; fuerza continuación para evitar loops infinitos.

---

## 6. Contrato común de los agentes

Todos los agentes heredan de `BaseAgent` y siguen esta secuencia:

1. `validate_input(state)`
2. `_build_prompt(state)`  
3. llamada LLM (`complete` o variante con tools)
4. `_parse_response(raw_response)`
5. `_update_state(state, data)`
6. emisión de auditoría (`audit_trail`)

Esto estandariza trazabilidad, errores y logging entre agentes.

---

## 7. Catálogo de agentes y conexiones

## 7.1 FASE 0 (opcional)

### `requirements_structuring`

- Entrada: `raw_preventa_input` (texto libre).
- Salida: `raw_process_input` estructurado + eventual `project_query` y `estimation_id`.
- Rol: convertir texto de preventa en estructura consumible por el resto del flujo.

## 7.2 FASE A (contexto)

### `process_context` (flujo activo en el grafo)

- Entrada: `raw_process_input`, `project_query`, exclusiones de proceso.
- Usa: Azure Search para recuperar evidencia RAG.
- Salida: `project_context` con `raw_search_results`, `retrieval_confidence`, `processes_analyzed`.

### `project_context` (agente también existente en el registro)

- Mantiene una estrategia RAG más extensa con extracción de hechos/hipótesis/preguntas abiertas.
- No está conectado como nodo principal en el grafo actual (`process_context` es el que se ejecuta).

## 7.3 FASE B

### `solution_classification`

- Entrada: `project_context`.
- Usa:
  - Curación de chunks FASE B.
  - Embeddings Azure OpenAI.
  - Contexto histórico SQL (si está habilitado).
- Salida:
  - `solution_profile`
  - `curated_context`
  - `historical_sql_context`
  - `workbook_json` enriquecido (estrategia, PERT, generación/captura de valor).

## 7.4 FASE C

### `pattern_recommendation`

- Entrada: `project_context` + `solution_profile`.
- Usa dual retrieval en índice global + catálogo de patrones.
- Salida: `recommendation_bundle` + warnings no bloqueantes.

## 7.5 Agentes de consolidación técnica

### `functional_scope`
- Entrada: `project_context`, `solution_profile`.
- Salida: `functional_scope`.

### `parametric_estimation`
- Entrada: `solution_profile`, `functional_scope`.
- Salida: `estimation_metrics`.

### `cloud_architecture`
- Entrada: `solution_profile`, `functional_scope`, `project_context`.
- Usa tools para precios Azure y docs Learn (según disponibilidad).
- Salida: `cloud_architecture`.

### `staffing`
- Entrada: `estimation_metrics`.
- Salida: `staffing_plan`.

### `risk_analysis`
- Entrada: `solution_profile`, `functional_scope`, `estimation_metrics`.
- Salida: `risk_profile` y actualización de `confidence_scores.overall`.

### `excel_aggregator`
- Entrada: estado completo (o parcial, con warning).
- Salida: consolidación final, generación de resumen ejecutivo y cierre.

---

## 8. Mapa de dependencias de datos entre agentes

```mermaid
flowchart TB
    RPC[raw_preventa_input] --> RS[requirements_structuring]
    RS --> RPI[raw_process_input]

    RPI --> PC[process_context]
    PC --> C1[project_context]

    C1 --> SC[solution_classification]
    SC --> C2[solution_profile]
    SC --> CC[curated_context]
    SC --> WB[workbook_json]

    C1 --> PR[pattern_recommendation]
    C2 --> PR
    PR --> RB[recommendation_bundle]

    C1 --> FS[functional_scope]
    C2 --> FS
    FS --> FSO[functional_scope]

    C2 --> PE[parametric_estimation]
    FSO --> PE
    PE --> EM[estimation_metrics]

    C2 --> CA[cloud_architecture]
    FSO --> CA
    CA --> ARCH[cloud_architecture]

    EM --> ST[staffing]
    ST --> SP[staffing_plan]

    C2 --> RA[risk_analysis]
    FSO --> RA
    EM --> RA
    RA --> RP[risk_profile]

    RP --> EA[excel_aggregator]
    SP --> EA
    ARCH --> EA
    WB --> EA
```

---

## 9. Endpoints y rutas de ejecución

### Endpoint principal

- `POST /poc/estimate`
  - Valida request.
  - Construye `GraphState` inicial.
  - Ejecuta LangGraph.
  - Convierte `ProjectEstimationState` a `EstimateResponse`.

### Endpoint de salud

- `GET /poc/health`

---

## 10. Observabilidad y resiliencia

- Logging estructurado por agente/nodo.
- `audit_trail` con ejecución por agente (timestamps, hashes, estado success/fail).
- `confidence_scores` por sección + overall.
- Estrategias de continuidad:
  - retry en validación de contexto.
  - continuación controlada en validación final para evitar bucles.

---

## 11. Otros entrypoints (fuera del foco actual)

Existen rutas alternativas que también pueden invocar agentes o grafos de forma distinta, por ejemplo:

- `EstimationService` (`src/application/services/estimation_service.py`).
- `EstimationFlow` (`src/services/estimation_flow.py`), usado para respuestas tipadas y utilidades compartidas con la API.

**Decisión de alcance:** las mejoras de arquitectura, pruebas y refactor se priorizan sobre el **camino HTTP + LangGraph** descrito en la sección 9. Los demás entrypoints se mantienen o convergen después, si hace falta, hacia el mismo `build_estimation_graph` + mismo `GraphState` inicial.

---

## 12. Decisiones arquitectónicas clave

1. **Estado como contrato** entre agentes.
2. **Agentes especializados** por responsabilidad.
3. **Orquestación declarativa** (grafo) con validaciones y ruteo.
4. **DI por registro** para ensamblaje flexible de infraestructura.
5. **Capas separadas** para aislar dominio de adaptadores externos.

---

## 13. Guía rápida para nuevos desarrolladores

Si quieres entender el flujo en menos de 30 minutos:

1. Lee `src/orchestration/graph_builder.py`.
2. Revisa `src/domain/state/project_estimation_state.py`.
3. Abre `src/registries/agents_registry.py` para ver inyección de dependencias.
4. Recorre agentes en este orden:
   - `process_context`
   - `solution_classification`
   - `pattern_recommendation`
   - `functional_scope`
   - `parametric_estimation`
   - `cloud_architecture`
   - `staffing`
   - `risk_analysis`
   - `excel_aggregator`

---

## 14. Refactor y buenas prácticas (alcance: solo flujo LangGraph)

Prioridad sugerida dentro del camino `build_estimation_graph` → nodos → agentes:

| Prioridad | Tema | Motivo |
|-----------|------|--------|
| 1 | **Unificar criterio de contexto** entre `process_context` (nodo del grafo) y `project_context` (registrado pero no usado como nodo) | Evita dos implementaciones RAG/contexto y reduce confusión en el equipo. |
| 2 | **Quitar dependencia de internals** (`_client`, `_to_domain_model`, `SearchClient` manual) en agentes que ejecuta el grafo | Los nodos llaman siempre al mismo registro; el contrato de búsqueda debe ser estable. |
| 3 | **Formalizar estado transitorio** (`_temp_*` en agentes) como campos de `ProjectEstimationState` o solo en `GraphState` | Mismo patrón que `curated_context`: sin `hasattr`/`delattr` sobre el agregado. |
| 4 | **Política de errores en `nodes.py`** | Hoy se captura `Exception` y el grafo sigue; conviene documentar y acotar (¿cuándo fallar el grafo vs. marcar `error_message`?). |
| 5 | **Extraer ruteo del builder** | Las lambdas `route_context_validation` / `route_final_validation` dentro de `graph_builder.py` pueden vivir en `edges.py` para testearlas aisladas. |
| 6 | **Tests de integración del grafo** | Mock de LLM/Search; verificar orden de nodos y que `validation_passed` / `retry_count` se comportan como se espera. |

Lo que **no** bloquea el flujo LangGraph pero sigue siendo deuda global: duplicidad de `SQLSettings`, orden de registries con prefijos tipo `aaa_`, y limpieza de `EstimationService`/`EstimationFlow` cuando se decida unificar entrypoints.

