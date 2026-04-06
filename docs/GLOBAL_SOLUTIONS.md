# 🏗️ Soluciones Globales Consolidadas

Este módulo implementa un sistema de **consolidación de soluciones** que analiza chunks documentales de proyectos reales y construye registros estructurados de soluciones arquitectónicas.

---

## 📊 **ARQUITECTURA**

```
coa-propuestas-dev (índice fuente)
       ├── 1,296 chunks documentales
       ├── 35 process_id únicos
       └── Categorías: arquitectura, infraestructura, datos, integraciones, seguridad, esfuerzo
                   ↓
         [build_global_solutions.py]
                   ↓
              LLM Analysis
        (capabilities, patterns,
         canonical architecture)
                   ↓
         Embeddings (1536 dims)
                   ↓
coa-soluciones-dev (índice destino)
       └── 33 soluciones consolidadas
```

---

## 🎯 **OBJETIVO**

Transformar documentos técnicos dispersos (propuestas, estimaciones, arquitecturas) en **registros de solución estructurados y buscables** que capturen:

1. **Capabilities**: Capacidades técnicas de la solución
2. **Pattern IDs**: Patrones arquitectónicos aplicables
3. **Canonical Architecture**: Estructura arquitectónica normalizada (JSON)
4. **Summary Text**: Resumen ejecutivo de la solución
5. **Source Refs**: Referencias a documentos origen
6. **Embeddings**: Búsqueda semántica de soluciones similares

---

## 🔧 **PROCESO DE CONSOLIDACIÓN**

### **1. Listado de Procesos**
```python
# Lista todos los process_id únicos en coa-propuestas-dev
process_ids = listar_process_ids(source_client)
# Resultado: 35 procesos
```

### **2. Recuperación de Chunks por Categoría**
Para cada `process_id`, se recuperan **top-k chunks** por categoría:

| Categoría | Doc Types | Propósito |
|-----------|-----------|-----------|
| `arquitectura` | propuesta_tecnica, arquitectura_solucion | Diseño de solución |
| `infraestructura` | propuesta_tecnica, documento_tecnico | Componentes cloud/on-premise |
| `datos` | propuesta_tecnica, documento_tecnico | Estrategia de datos |
| `integraciones` | propuesta_tecnica, documento_tecnico | Integraciones externas |
| `seguridad` | propuesta_tecnica, documento_tecnico | Requisitos de seguridad |
| `esfuerzo` | estimacion_esfuerzo, formulario_tecnico | Estimaciones de esfuerzo |

**Default**: `top-k = 5` chunks por categoría → **30 chunks máximo por proceso**

### **3. Construcción de SolutionRecord con LLM**
```python
solution_record = {
  "capabilities": [...],           # 10 capacidades técnicas
  "pattern_ids": [...],            # Patrones arquitectónicos
  "canonical_architecture_json": {
    "layers": [...],
    "components": [...],
    "integrations": [...]
  },
  "summary_text": "...",           # Resumen ejecutivo (150-300 palabras)
  "source_refs": [...],            # Documentos referenciados
  "doc_types_included": [...],     # Tipos de doc procesados
  "total_chunks_processed": 30
}
```

### **4. Generación de Embeddings**
- Modelo: `text-embedding-ada-002` (1536 dims)
- Input: `summary_text` (resumen ejecutivo)
- Output: Vector para búsqueda semántica

### **5. Indexación en Azure Search**
- Índice: `coa-soluciones-dev`
- ID sanitizado: `sol-{clean_process_id}-{hash_md5}`
- Metadata: `created_at`, `total_chunks_processed`

---

## 🚀 **USO**

### **Construir Soluciones Globales**

```bash
# Construir todas las soluciones (35 procesos)
python scripts/build_global_solutions.py --top-k 5

# Solo primeros 10 procesos (prueba)
python scripts/build_global_solutions.py --max-processes 10 --top-k 5

# Más chunks por categoría (mejor calidad, más lento)
python scripts/build_global_solutions.py --top-k 10
```

### **Verificar Soluciones**

```bash
python scripts/verificar_soluciones.py
```

### **Crear Índice (primera vez)**

```bash
python scripts/crear_indice_coa_soluciones.py

# Recrear (si ya existe)
python scripts/crear_indice_coa_soluciones.py --force
```

---

## 📈 **RESULTADOS ACTUALES**

### **Índice: coa-soluciones-dev**
- **Total soluciones**: 33 (de 35 procesos)
- **Tasa de éxito**: 94% (2 procesos sin chunks)
- **Promedio chunks/proceso**: ~20 chunks
- **Embeddings**: 1536 dims (text-embedding-ada-002)

### **Ejemplos de Soluciones Consolidadas**

| Process ID | Capabilities | Patterns | Chunks |
|------------|--------------|----------|--------|
| `Alterna Angular` | Modernización legacy, Desacoplamiento, Migración cloud | microservices-api-gateway, hybrid-cloud | 30 |
| `RN-TYD-0753-2` | Procesamiento imágenes, ETL geoespacial, APIs externas | data-lake-analytics, event-driven | 30 |
| `MT-GTI-0309` | SuperApp móvil, Microfrontends, Multi-tenant | microfrontend-mobile, microservices | 26 |

---

## 🔍 **CASOS DE USO**

### **1. Búsqueda de Soluciones Similares**
```python
# Buscar soluciones con capacidades de ML
results = client.search(
    search_text="machine learning data lake analytics",
    select="process_id,capabilities,pattern_ids,summary_text",
    top=5
)
```

### **2. Filtros por Patrones Arquitectónicos**
```python
# Soluciones que usan microservicios
results = client.search(
    search_text="*",
    filter="pattern_ids/any(p: p eq 'microservices-api-gateway')"
)
```

### **3. Búsqueda Vectorial (Semántica)**
```python
# Generar embedding de consulta
query_embedding = await openai_client.embeddings.create(
    input="necesito migrar una aplicación legacy a cloud con modernización",
    model="text-embedding-ada-002"
)

# Buscar soluciones similares
from azure.search.documents.models import VectorizedQuery
results = client.search(
    search_text=None,
    vector_queries=[VectorizedQuery(
        vector=query_embedding.data[0].embedding,
        k_nearest_neighbors=5,
        fields="solution_vector"
    )]
)
```

### **4. Recomendaciones para Agentes LLM**
```python
# Enriquecer contexto de SolutionClassificationAgent
# con soluciones reales de proyectos similares
def enrich_with_global_solutions(project_query):
    similar_solutions = search_similar_solutions(project_query)
    context = "\n".join([
        f"Solución: {sol['process_id']}\n"
        f"Capabilities: {', '.join(sol['capabilities'])}\n"
        f"Patterns: {', '.join(sol['pattern_ids'])}\n"
        f"Summary: {sol['summary_text'][:300]}...\n"
        for sol in similar_solutions[:3]
    ])
    return context
```

---

## 🏗️ **ESTRUCTURA DEL ÍNDICE**

```json
{
  "solution_id": "sol-Alterna_Angular-26b78f2dc6254a31",
  "process_id": "Alterna Angular",
  "capabilities": [
    "Modernización de aplicaciones legacy",
    "Desacoplamiento de lógica de negocio",
    "Migración de sistemas on-premise a nube",
    "..."
  ],
  "pattern_ids": [
    "microservices-api-gateway",
    "hybrid-cloud-integration",
    "single-page-application"
  ],
  "canonical_architecture_json": "{...}",
  "summary_text": "La solución propuesta aborda la modernización de aplicaciones legacy...",
  "source_refs": [
    "Propuesta_Tecnica_Alterna.pdf",
    "Estimacion_Esfuerzo_Alterna.xlsx"
  ],
  "doc_types_included": ["propuesta_tecnica", "estimacion_esfuerzo"],
  "total_chunks_processed": 30,
  "created_at": "2026-03-02T10:30:00Z",
  "solution_vector": [0.123, -0.456, ...]
}
```

---

## 📊 **MÉTRICAS DE CALIDAD**

| Métrica | Valor | Target |
|---------|-------|--------|
| Cobertura de procesos | 94% (33/35) | >90% |
| Promedio chunks/solución | ~20 | 15-30 |
| Capabilities/solución | 10 | 8-12 |
| Patterns/solución | 2-4 | 2-5 |
| Latencia LLM | ~3s/solución | <5s |
| Latencia embeddings | ~0.5s/solución | <1s |

---

## 🔧 **ARQUITECTURA TÉCNICA**

### **Componentes**
1. **ExtractorFactory**: Recupera chunks de `coa-propuestas-dev`
2. **LLM Classifier**: Construye `SolutionRecord` estructurado
3. **Embedding Generator**: text-embedding-ada-002 (Azure OpenAI)
4. **Search Indexer**: Sube a `coa-soluciones-dev`

### **Dependencias**
- Azure Search (CoA DEV): https://search-coa-dev-eastus2-001.search.windows.net
- Azure OpenAI: `gpt-4.1-CoA`, `text-embedding-ada-002`
- Python: `azure-search-documents`, `openai`

---

## 🎯 **BENEFICIOS**

1. **Reutilización**: Aprende de proyectos anteriores
2. **Búsqueda inteligente**: Encuentra soluciones similares por semántica
3. **Normalización**: Estructura común (capabilities, patterns, architecture)
4. **Escalabilidad**: Crece automáticamente con nuevos proyectos
5. **Integración con agentes**: Enriquece contexto de estimación

---

## 📝 **PRÓXIMOS PASOS**

- [ ] Integrar con `SolutionClassificationAgent` para recomendaciones
- [ ] Crear API endpoint `/api/solutions/search` 
- [ ] Implementar dashboard de visualización de soluciones
- [ ] Agregar versionamiento de soluciones (v1, v2, etc.)
- [ ] Enriquecer con métricas de proyecto (costo, duración, equipo)

---

**Última actualización**: 2026-03-02  
**Total soluciones**: 33  
**Estado**: ✅ Producción
