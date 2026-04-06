# 🚀 Inicio Rápido - Sistema Completo

Este documento explica cómo iniciar el **sistema completo** (Backend FastAPI + Frontend Streamlit) para el PoC de Estimación EPM.

---

## 📋 Requisitos Previos

- **Python 3.9+**
- **Git** (para clonar el repositorio)
- **PowerShell** (en Windows) o **Bash** (en Linux/Mac)

---

## ⚡ Inicio Rápido (Método Automático)

### Windows (PowerShell)

#### 1. Iniciar el Backend (Terminal 1)

```powershell
# Desde la raíz del proyecto
cd c:\Users\omar.vargas\Documents\Global_mvm\tool-estimacion
.\.venv\Scripts\Activate.ps1
python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

**Deberías ver:**
```
✅ Uvicorn running on http://0.0.0.0:8000
✅ Application startup complete
```

#### 2. Iniciar el Frontend (Terminal 2)

**Opción A: Con script automático**
```powershell
# Desde la raíz del proyecto
.\start_frontend.ps1
```

**Opción B: Manual**
```powershell
cd frontend_streamlit
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

**Deberías ver:**
```
  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8501
```

---

## 🔗 URLs del Sistema

Una vez iniciados ambos servicios:

| Servicio | URL | Descripción |
|----------|-----|-------------|
| **Backend API** | http://localhost:8000 | FastAPI (Agentes) |
| **API Docs (Swagger)** | http://localhost:8000/docs | Documentación interactiva |
| **API Health** | http://localhost:8000/poc/health | Verificación de salud |
| **Frontend Streamlit** | http://localhost:8501 | Interfaz de usuario |

---

## 📖 Flujo de Uso Completo

### 1️⃣ Verificar que el Backend esté Activo

Abre tu navegador en: http://localhost:8000/docs

Deberías ver la documentación de Swagger con el endpoint `/poc/estimate`.

### 2️⃣ Abrir el Frontend Streamlit

Abre tu navegador en: http://localhost:8501

### 3️⃣ Probar la Conexión

En el **sidebar** del frontend:
- Haz clic en **"🔌 Probar Conexión"**
- Deberías ver: ✅ `Backend healthy: poc-estimation v1.0.0`

### 4️⃣ Ejecutar una Estimación

1. **Revisa el JSON precargado** (ya tiene un ejemplo completo)
2. **Haz clic en "🚀 Ejecutar Estimación (POST)"**
3. **Espera 30-60 segundos** (el LLM está procesando)
4. **Revisa los resultados** en los tabs:
   - 📊 **Resumen**: Métricas principales
   - 📑 **Hojas Excel**: Visualización de tablas
   - 🔍 **JSON Raw**: Respuesta completa para debugging

### 5️⃣ Descargar el Excel

En el tab "📑 Hojas Excel":
- Navega por las diferentes hojas usando los tabs
- Al final, haz clic en **"⬇️ Descargar Excel (.xlsx)"**

---

## 🛑 Detener los Servicios

### Detener el Backend
En la terminal donde corre FastAPI, presiona: `Ctrl + C`

### Detener el Frontend
En la terminal donde corre Streamlit, presiona: `Ctrl + C`

---

## 🔧 Configuración Avanzada

### Variables de Entorno del Backend

Archivo: `.env` (en la raíz del proyecto)

```bash
# Azure OpenAI
AZURE_OPENAI_API_KEY=tu_key_aqui
AZURE_OPENAI_ENDPOINT=https://tu-endpoint.openai.azure.com
AZURE_OPENAI_DEPLOYMENT=gpt-4-turbo
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Azure Search
AZURE_SEARCH_ENDPOINT=https://tu-search.search.windows.net
AZURE_SEARCH_API_KEY=tu_search_key
AZURE_SEARCH_INDEX_NAME=contratos-historicos

# Embeddings
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-ada-002
AZURE_OPENAI_EMBEDDING_API_VERSION=2023-05-15
```

### Variables de Entorno del Frontend

Archivo: `frontend_streamlit/.env` (opcional)

```bash
BACKEND_URL=http://localhost:8000
ESTIMATE_ENDPOINT=/poc/estimate
REQUEST_TIMEOUT=120
```

> **Nota:** Si no creas este archivo, el frontend usará valores por defecto que funcionan con el backend local.

---

## 📂 Estructura del Proyecto

```
tool-estimacion/
├── src/
│   ├── agents/              # Agentes (project_context, solution_classification, etc.)
│   ├── api/                 # FastAPI (routes, models, main.py)
│   ├── services/            # Lógica de negocio (estimation_flow.py)
│   └── domain/              # Modelos de datos (ProjectEstimationState, etc.)
├── frontend_streamlit/      # Frontend Streamlit
│   ├── app.py              # Aplicación principal
│   ├── requirements.txt    # Dependencias
│   ├── env.example         # Ejemplo de variables de entorno
│   └── README.md           # Documentación del frontend
├── .venv/                   # Entorno virtual del backend
├── requirements.txt         # Dependencias del backend
├── .env                     # Variables de entorno (NO COMMITEAR)
├── start_frontend.ps1       # Script de inicio rápido del frontend
└── README.md                # Esta documentación
```

---

## 🐛 Troubleshooting

### ❌ Error: "ModuleNotFoundError: No module named 'streamlit'"

**Causa:** No activaste el entorno virtual del frontend

**Solución:**
```powershell
cd frontend_streamlit
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### ❌ Error: "No se pudo conectar al backend"

**Causa:** El backend no está corriendo

**Solución:**
1. Abre una terminal nueva
2. Activa el entorno virtual del backend: `.\.venv\Scripts\Activate.ps1`
3. Inicia FastAPI: `python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000`
4. Verifica que esté corriendo: http://localhost:8000/docs

### ❌ Error: "Timeout después de 120 segundos"

**Causa:** El LLM está tardando más de lo esperado

**Solución:**
1. En el **sidebar** del frontend, aumenta el timeout a 180 o 240 segundos
2. Reintenta la estimación

### ⚠️ Puerto 8501 ya está en uso

**Causa:** Ya hay una instancia de Streamlit corriendo

**Solución:**
```powershell
# Detener el proceso que usa el puerto 8501
Get-Process | Where-Object {$_.ProcessName -like "*streamlit*"} | Stop-Process -Force

# O cambiar el puerto
streamlit run app.py --server.port 8502
```

---

## 📊 Ejemplo de Uso

### Request (Body JSON)

```json
{
  "estimation_id": "EPM-ML-ALCANTARILLADO-2026",
  "project_name": "Despliegue productivo de modelo ML para predicción de fallas en redes de alcantarillado",
  "client_name": "Empresas Públicas de Medellín (EPM)",
  "sector": "servicios_publicos",
  "business_drivers": [
    "Optimizar la priorización de intervenciones en redes",
    "Reducir costos de mantenimiento correctivo"
  ],
  "technical_drivers": [
    "Migrar notebooks experimentales a entorno productivo",
    "Automatizar pipelines de entrenamiento y scoring"
  ],
  "requirements_summary": "EPM requiere escalar a ambiente productivo un modelo de machine learning..."
}
```

### Response (Resumida)

```json
{
  "estimation_id": "EPM-ML-ALCANTARILLADO-2026",
  "solution_profile": {
    "project_type": "ai_ml_solution",
    "complexity_level": "high",
    "architecture_patterns": [...]
  },
  "workbook_json": {
    "sheets": [
      {"name": "1. Info General", "rows": [...]},
      {"name": "2. TECNICO", "rows": [...]},
      ...
    ]
  }
}
```

---

## 🎯 Próximos Pasos

1. ✅ **Sistema funcionando localmente**
2. 🔄 **Desplegar en Azure** (Container Apps + App Service)
3. 🔒 **Agregar autenticación** (Azure AD / Entra ID)
4. 📊 **Agregar telemetría** (Application Insights)
5. 🚀 **CI/CD** (Azure DevOps Pipelines)

---

## 📝 Notas Importantes

- **No commitear el archivo `.env`** (contiene secretos)
- **El frontend NO modifica el backend** (están completamente desacoplados)
- **El Excel generado es 100% compatible con Microsoft Excel y Google Sheets**
- **Todos los tiempos de respuesta dependen de Azure OpenAI** (30-60 segundos es normal)

---

## 🆘 Soporte

Si tienes problemas:

1. **Revisa los logs** en ambas terminales
2. **Verifica las URLs** en el sidebar del frontend
3. **Consulta el JSON Raw** en el tab "🔍 JSON Raw" para debugging
4. **Revisa la documentación** de FastAPI en http://localhost:8000/docs

---

**¡Sistema listo para estimar proyectos! 🚀**
