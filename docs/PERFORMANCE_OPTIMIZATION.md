# Optimización de Performance del Pipeline de Estimación

## Análisis Actual

### Fases del Pipeline

1. **FASE 0** (opcional): Estructuración de texto plano → ~15-30s
2. **FASE A**: Recuperación RAG (Azure Search) → ~10-20s
3. **FASE B**: Clasificación + Generación Excel → ~40-60s
4. **FASE C**: Recomendación Dual → ~20-30s

**Tiempo Total Estimado**: 70-140 segundos (1.2-2.3 minutos)

### Cuellos de Botella Principales

1. **LLM Calls (Azure OpenAI)**: 60-80% del tiempo total
   - Cada llamada: 10-30 segundos
   - 4-7 llamadas en total (depende de las fases)
   - Generación de tokens: ~2000-8000 por respuesta

2. **RAG Retrieval (Azure Search)**: 10-15% del tiempo
   - Búsqueda vectorial: ~5-10s
   - Generación de embeddings: ~2-5s
   - Múltiples búsquedas si hay varios índices

3. **SQL Context (si está habilitado)**: 5-10% del tiempo
   - Conexión: ~1-2s
   - Queries: ~2-5s
   - Fuzzy matching: ~1-3s

---

## Estrategias de Optimización

### 🟢 **Nivel 1: SIN Sacrificar Calidad** (Reducción: 20-30%)

#### 1.1. Reducir Top-K en RAG
```python
# Archivo: src/agents/solution_classification_agent.py
# ANTES
candidate_pool_top_k=40
final_top_k=12

# DESPUÉS
candidate_pool_top_k=30  # Reduce 25%
final_top_k=10           # Reduce 17%
```
**Impacto**: -5 a -10 segundos
**Trade-off**: Mínimo, la calidad se mantiene con 10 chunks

#### 1.2. Optimizar Prompts (Más Concisos)
```python
# Reducir instrucciones redundantes
# Usar lenguaje más directo
# Eliminar ejemplos innecesarios en prompts
```
**Impacto**: -3 a -5 segundos (menos tokens = respuesta más rápida)
**Trade-off**: Ninguno si se hace bien

#### 1.3. Caché de Embeddings
```python
# Implementar caché para queries frecuentes
# Guardar embeddings de proyectos comunes
# TTL: 24 horas
```
**Impacto**: -2 a -5 segundos
**Trade-off**: Ninguno (solo usa más memoria)

#### 1.4. Paralelizar Búsquedas Independientes
```python
# Ejecutar búsquedas en índices simultáneamente
# Usar asyncio.gather() para parallel execution
```
**Impacto**: -5 a -10 segundos
**Trade-off**: Ninguno

**Tiempo Total Después**: 55-100 segundos (0.9-1.7 minutos) ✅

---

### 🟡 **Nivel 2: Trade-offs Menores** (Reducción: 40-50%)

#### 2.1. Reducir Max Tokens del LLM
```python
# ANTES: max_tokens=8000
# DESPUÉS: max_tokens=4000
```
**Impacto**: -10 a -15 segundos
**Trade-off**: Respuestas más concisas, menos detalle en descripciones

#### 2.2. Simplificar Workbook Excel
```python
# Reducir de 7 hojas a 5 hojas más importantes:
# - servicios
# - estimacion_funcional
# - estrategia_de_implementacion
# - plan_de_equipo
# - riesgos_y_supuestos
# 
# Omitir:
# - cronograma_tentativo
# - resumen_ejecutivo
```
**Impacto**: -8 a -12 segundos
**Trade-off**: Menos información en el Excel final

#### 2.3. Deshabilitar SQL Context (si está habilitado)
```python
# En .env:
DB_ENABLED=false
```
**Impacto**: -5 a -10 segundos
**Trade-off**: Sin enriquecimiento de datos históricos SQL

#### 2.4. Reducir Temperature del LLM
```python
# ANTES: temperature=0.7
# DESPUÉS: temperature=0.3
```
**Impacto**: -2 a -5 segundos (respuestas más determinísticas)
**Trade-off**: Menos creatividad, más predecible

**Tiempo Total Después**: 35-70 segundos (0.6-1.2 minutos) ✅

---

### 🔴 **Nivel 3: Trade-offs Mayores** (Reducción: 60-70%)

#### 3.1. Deshabilitar Fase C (Recomendación Dual)
```python
# Modificar workflow para saltar Fase C
# Solo ejecutar Fase A + Fase B
```
**Impacto**: -20 a -30 segundos
**Trade-off**: Sin recomendaciones de patrones arquitectónicos

#### 3.2. Usar Modelo más Rápido
```python
# ANTES: gpt-4 / gpt-4-turbo
# DESPUÉS: gpt-4o-mini / gpt-3.5-turbo
```
**Impacto**: -15 a -25 segundos
**Trade-off**: Menor calidad en respuestas, menos precisión

#### 3.3. Reducir Drásticamente Chunks RAG
```python
# ANTES: final_top_k=12
# DESPUÉS: final_top_k=5
```
**Impacto**: -5 a -8 segundos
**Trade-off**: Menos contexto, estimaciones menos precisas

#### 3.4. Workbook Simplificado (Solo 3 Hojas)
```python
# Solo:
# - servicios
# - estimacion_funcional
# - riesgos_y_supuestos
```
**Impacto**: -12 a -18 segundos
**Trade-off**: Excel muy simplificado

**Tiempo Total Después**: 20-40 segundos (0.3-0.7 minutos) ✅

---

## Recomendación por Escenario

### ✅ **Escenario 1: Producción Normal** (Recomendado)
- Aplicar **Nivel 1** completo
- Aplicar **2.1** (max_tokens=5000) y **2.4** (temperature=0.4)
- **Tiempo esperado**: 45-80 segundos
- **Trade-off**: Mínimo

### ⚡ **Escenario 2: Demo/Preview Rápido**
- Aplicar **Nivel 1** + **Nivel 2** completo
- Deshabilitar SQL Context
- **Tiempo esperado**: 35-60 segundos
- **Trade-off**: Moderado (menos detalle)

### 🚀 **Escenario 3: Ultra-Rápido (para testing)**
- Aplicar todo **Nivel 1** + **Nivel 2** + **3.1** (sin Fase C)
- Reducir workbook a 3 hojas
- **Tiempo esperado**: 25-45 segundos
- **Trade-off**: Alto (funcionalidad reducida)

---

## Implementación Práctica

### Opción A: Variables de Entorno

Agregar a `.env`:

```bash
# Optimización de Performance
OPTIMIZATION_LEVEL=1  # 1=Bajo, 2=Medio, 3=Alto
MAX_TOKENS=5000
TOP_K_RAG=10
ENABLE_PHASE_C=true
ENABLE_SQL_CONTEXT=true
LLM_TEMPERATURE=0.4
```

### Opción B: Archivo de Configuración

Crear `src/config/performance_config.py`:

```python
from pydantic import BaseModel, Field

class PerformanceConfig(BaseModel):
    """Configuración de optimización de performance."""
    
    optimization_level: int = Field(1, ge=1, le=3)
    max_tokens: int = Field(5000, ge=1000, le=8000)
    top_k_rag: int = Field(10, ge=5, le=20)
    enable_phase_c: bool = Field(True)
    enable_sql_context: bool = Field(True)
    llm_temperature: float = Field(0.4, ge=0.0, le=1.0)
    parallel_search: bool = Field(True)
    cache_embeddings: bool = Field(True)
```

### Opción C: Modo "Fast" en Frontend

Agregar checkbox en Streamlit:

```python
fast_mode = st.sidebar.checkbox(
    "Modo Rápido",
    value=False,
    help="Reduce tiempo de ejecución (menos detalle)"
)

if fast_mode:
    body_dict["__fast_mode__"] = True
```

---

## Cómo Medir Mejoras

### 1. Ejecutar Análisis Baseline
```powershell
python scripts\analyze_performance.py
```

### 2. Aplicar Optimizaciones

### 3. Re-ejecutar Análisis

### 4. Comparar Resultados

**Métricas Clave:**
- Tiempo total
- Tiempo por agente
- Tamaño de respuesta
- Calidad de resultados (manual)

---

## Monitoreo Continuo

### Agregar Logs de Timing

En cada agente:

```python
import time

start_time = time.time()
# ... ejecutar lógica ...
end_time = time.time()

self._logger.info(f"[PERF] {self.name} completed in {end_time - start_time:.2f}s")
```

### Dashboard de Performance (Futuro)

- Gráficas de tiempo por agente
- Tendencias históricas
- Alertas si supera umbral

---

## Resumen de Impactos

| Nivel | Tiempo Final | Reducción | Trade-off | Recomendado |
|-------|-------------|-----------|-----------|-------------|
| **Original** | 70-140s | - | - | - |
| **Nivel 1** | 55-100s | 20-30% | Ninguno | ✅ Sí |
| **Nivel 2** | 35-70s | 40-50% | Menor | ⚠️ Demo |
| **Nivel 3** | 20-40s | 60-70% | Mayor | ❌ Solo test |

---

## Próximos Pasos

1. **Ejecutar** `python scripts\analyze_performance.py` para ver baseline
2. **Decidir** qué nivel de optimización aplicar
3. **Implementar** cambios graduales
4. **Medir** impacto
5. **Ajustar** según necesidad

**Pregunta Clave**: ¿Qué es más importante para tu caso de uso?
- ⚡ **Velocidad** → Nivel 2-3
- 🎯 **Calidad** → Nivel 1
- ⚖️ **Balance** → Nivel 1 + algunas de Nivel 2

---

**Fecha**: 2026-03-11  
**Versión**: 1.0
