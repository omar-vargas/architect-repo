# 🎯 Catálogo de Patrones Arquitectónicos

Este módulo implementa un **índice Azure AI Search especializado** (`patterns-catalog`) para almacenar y consultar patrones arquitectónicos reutilizables.

---

## 📊 **CARACTERÍSTICAS**

### **Separación de Concerns**
- **Índice independiente**: `patterns-catalog` NO mezcla chunks documentales
- **Diseño especializado**: Optimizado para patrones arquitectónicos
- **Búsqueda vectorial**: Embeddings de patrones para búsqueda semántica
- **Facetas y filtros**: Por capacidades, componentes, cloud provider

### **Estructura de Datos**

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `pattern_id` | String (key) | Identificador único del patrón |
| `pattern_name` | String | Nombre descriptivo |
| `description` | String | Descripción detallada del patrón |
| `capabilities` | String[] | Capacidades que proporciona |
| `recommended_components` | String[] | Componentes técnicos recomendados |
| `cloud_mapping` | String (JSON) | Mapeo a Azure, AWS, GCP |
| `pattern_text` | String | Texto completo para búsqueda |
| `pattern_vector` | Float[] (1536) | Embedding vectorial |

---

## 🚀 **USO**

### **1. Crear el Índice**

```bash
# Primera vez
python scripts/crear_indice_patterns_catalog.py

# Recrear (eliminar y crear de nuevo)
python scripts/crear_indice_patterns_catalog.py --force
```

### **2. Cargar Patrones**

```bash
python scripts/load_patterns_catalog.py
```

El script:
- Lee `data/patterns_catalog.json`
- Genera embeddings con Azure OpenAI
- Indexa en Azure AI Search

### **3. Verificar Patrones**

```bash
python scripts/verificar_patterns_catalog.py
```

---

## 📦 **PATRONES INCLUIDOS**

| ID | Patrón | Capacidades Clave |
|----|--------|-------------------|
| `microservices-api-gateway` | Microservicios con API Gateway | Escalabilidad independiente, API centralizado |
| `event-driven-architecture` | Arquitectura Orientada a Eventos | Desacoplamiento, procesamiento asíncrono |
| `serverless-backend` | Backend Serverless | Escalado automático, costo por uso |
| `data-lake-analytics` | Data Lake para Analítica | Big Data, ML a escala |
| `cicd-devops-pipeline` | CI/CD DevOps Pipeline | Integración continua, IaC |
| `real-time-streaming` | Procesamiento en Tiempo Real | Baja latencia, análisis en streaming |

---

## 🔍 **BÚSQUEDA DE PATRONES**

### **Búsqueda por Texto**
```python
from azure.search.documents import SearchClient

results = client.search(
    search_text="microservices api gateway",
    select="pattern_name,description,capabilities"
)
```

### **Búsqueda Vectorial (Semántica)**
```python
# Generar embedding de la consulta
embedding = await openai_client.embeddings.create(
    input="necesito escalar servicios independientemente",
    model="text-embedding-ada-002"
)

# Buscar patrones similares
results = client.search(
    search_text=None,
    vector_queries=[VectorizedQuery(
        vector=embedding.data[0].embedding,
        k_nearest_neighbors=3,
        fields="pattern_vector"
    )]
)
```

### **Filtros por Capacidades**
```python
results = client.search(
    search_text="*",
    filter="capabilities/any(c: c eq 'Escalabilidad independiente')"
)
```

---

## 🏗️ **ARQUITECTURA**

```
data/
  └── patterns_catalog.json          ← Catálogo fuente (JSON)

scripts/
  ├── crear_indice_patterns_catalog.py   ← Crear índice Azure Search
  ├── load_patterns_catalog.py           ← Cargar patrones al índice
  └── verificar_patterns_catalog.py      ← Verificar patrones indexados

Azure AI Search:
  └── patterns-catalog (índice)
       ├── 6 patrones arquitectónicos
       ├── Búsqueda vectorial (embeddings 1536 dims)
       └── Facetas por capabilities y components
```

---

## ✨ **BENEFICIOS**

1. **Reutilización**: Patrones probados y documentados
2. **Búsqueda Inteligente**: Encuentra patrones por capacidades, no solo por nombre
3. **Multi-Cloud**: Mapeos a Azure, AWS y GCP
4. **Escalable**: Agrega nuevos patrones fácilmente a `patterns_catalog.json`
5. **Integrable**: Úsalo en agentes LLM para recomendaciones arquitectónicas

---

## 📝 **AGREGAR NUEVOS PATRONES**

1. Edita `data/patterns_catalog.json`:

```json
{
  "pattern_id": "mi-nuevo-patron",
  "pattern_name": "Mi Nuevo Patrón",
  "description": "Descripción detallada...",
  "capabilities": ["Cap 1", "Cap 2"],
  "recommended_components": ["Comp 1", "Comp 2"],
  "cloud_mapping": {
    "azure": { "component1": "Azure Service 1" },
    "aws": { "component1": "AWS Service 1" },
    "gcp": { "component1": "GCP Service 1" }
  }
}
```

2. Recarga el catálogo:

```bash
python scripts/load_patterns_catalog.py
```

---

## 📊 **ESTADO ACTUAL**

- **Índice**: `patterns-catalog` ✅
- **Total patrones**: 6 ✅
- **Embeddings**: text-embedding-ada-002 (1536 dims) ✅
- **Endpoint**: https://search-coa-dev-eastus2-001.search.windows.net ✅

---

## 🔗 **USO EN AGENTES**

Este catálogo será usado por:
- `SolutionClassificationAgent`: Para recomendar patrones arquitectónicos
- `TechnicalEstimationAgent`: Para mapear patrones a componentes técnicos
- `CloudMappingAgent`: Para traducir patrones a servicios específicos de cada cloud

---

**Última actualización**: 2026-03-02
