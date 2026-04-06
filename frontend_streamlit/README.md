# 📊 Frontend Streamlit - PoC Estimación EPM

Frontend interactivo desarrollado con **Streamlit** para el sistema de estimación multi-agente (Fase A + Fase B).

---

## 🚀 Características

- ✅ **Interfaz intuitiva** para construir y enviar requests al backend FastAPI
- ✅ **Editor JSON** integrado con ejemplo precargado
- ✅ **Visualización de resultados** como hojas de Excel (tabs + tablas)
- ✅ **Descarga de Excel** (.xlsx) generado desde el JSON de respuesta
- ✅ **Descarga de JSON** raw para debugging
- ✅ **Validación de conexión** al backend
- ✅ **Configuración flexible** (variables de entorno + sidebar)
- ✅ **Manejo robusto de errores** (timeouts, errores HTTP, JSON inválido)

---

## 📋 Requisitos Previos

- **Python 3.9+**
- **Backend FastAPI** corriendo en `http://localhost:8000` (o la URL configurada)

---

## 🛠️ Instalación

### 1. Crear entorno virtual

**Windows (PowerShell):**
```powershell
cd frontend_streamlit
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
cd frontend_streamlit
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 3. (Opcional) Configurar variables de entorno

Copia el archivo de ejemplo:
```bash
cp env.example .env
```

Edita `.env` con tus valores:
```bash
BACKEND_URL=http://localhost:8000
ESTIMATE_ENDPOINT=/poc/estimate
REQUEST_TIMEOUT=120
```

> **Nota:** Si no creas el `.env`, los valores por defecto funcionarán con el backend local.

---

## ▶️ Ejecutar el Frontend

Con el entorno virtual activado:

```bash
streamlit run app.py
```

Esto abrirá automáticamente tu navegador en `http://localhost:8501`.

---

## 📖 Cómo Usar

### 1️⃣ **Verificar Conexión**
- En el **sidebar** (panel izquierdo), haz clic en **"🔌 Probar Conexión"**
- Deberías ver: ✅ `Backend healthy: poc-estimation v1.0.0`

### 2️⃣ **Ingresar Requerimiento** (Opcional)
- En la sección **"1️⃣ Requerimiento del Proyecto"**, escribe una descripción libre
- Este texto se usará para completar el campo `requirements_summary` del JSON

### 3️⃣ **Revisar/Editar el Body JSON**
- En la sección **"2️⃣ Body JSON para el POST"**, revisa el JSON precargado
- Puedes editarlo manualmente o hacer clic en **"🔄 Cargar Ejemplo"** para restaurar el ejemplo

### 4️⃣ **Ejecutar Estimación**
- Haz clic en **"🚀 Ejecutar Estimación (POST)"**
- Espera 30-60 segundos (el LLM está procesando)

### 5️⃣ **Ver Resultados**
El resultado se muestra en 3 tabs:

#### 📊 **Resumen**
- Tipo de proyecto, complejidad, confianza
- Resumen de la solución
- Diferenciadores clave y desafíos técnicos

#### 📑 **Hojas Excel**
- Navegación por tabs (una por cada hoja)
- Visualización tipo tabla con `st.dataframe`
- Botón **"⬇️ Descargar Excel (.xlsx)"** al final

#### 🔍 **JSON Raw**
- JSON completo de la respuesta para debugging
- Botón **"💾 Descargar JSON"**

---

## 📂 Estructura de Archivos

```
frontend_streamlit/
├── app.py                 # Aplicación principal Streamlit
├── requirements.txt       # Dependencias Python
├── env.example           # Ejemplo de variables de entorno
└── README.md             # Esta documentación
```

---

## 🔧 Configuración Avanzada

### Cambiar el Backend URL
Tienes 3 opciones:

1. **En el sidebar** (temporal): Cambia la URL directamente en el campo "Backend URL"
2. **Variables de entorno** (persistente): Edita `.env` y define `BACKEND_URL=http://tu-backend.com`
3. **Por defecto en el código**: Edita `DEFAULT_BACKEND_URL` en `app.py`

### Ajustar el Timeout
El timeout por defecto es **120 segundos** (2 minutos). Si el backend tarda más:

1. **En el sidebar**: Ajusta el campo "Timeout (segundos)"
2. **Variables de entorno**: Define `REQUEST_TIMEOUT=180` en `.env`

---

## 🐛 Troubleshooting

### ❌ Error: "No se pudo conectar al backend"
- **Causa**: El backend no está corriendo o la URL es incorrecta
- **Solución**: 
  1. Asegúrate de que el backend FastAPI esté corriendo (`uvicorn src.api.main:app --reload`)
  2. Verifica la URL en el sidebar (debe ser `http://localhost:8000` por defecto)

### ❌ Error: "Timeout después de X segundos"
- **Causa**: El LLM está tardando más de lo esperado
- **Solución**: 
  1. Aumenta el timeout en el sidebar (ej. a 180 o 240 segundos)
  2. Verifica que el backend no esté bloqueado o procesando otra request

### ❌ Error: "Error al parsear el JSON"
- **Causa**: El JSON del body no es válido
- **Solución**: 
  1. Haz clic en **"🔄 Cargar Ejemplo"** para restaurar el JSON válido
  2. Usa un validador JSON online si editaste manualmente el JSON

### ⚠️ Warning: "No se encontraron hojas en la respuesta"
- **Causa**: La respuesta del backend no tiene el campo `workbook_json.sheets`
- **Solución**: 
  1. Esto es esperado si el backend no generó el workbook
  2. El frontend mostrará un fallback con `solution_profile` y `curated_context`

---

## 🔗 Endpoints del Backend

El frontend interactúa con estos endpoints:

| Endpoint | Método | Descripción |
|----------|--------|-------------|
| `/poc/health` | GET | Verificar salud del backend |
| `/poc/estimate` | POST | Ejecutar estimación (Fase A + B) |

---

## 🎨 Tecnologías Utilizadas

- **Streamlit**: Framework de UI
- **requests**: Cliente HTTP
- **pandas**: Manipulación de datos y generación de Excel
- **openpyxl**: Engine para escribir archivos Excel
- **python-dotenv**: Carga de variables de entorno

---

## 📝 Notas

- El frontend **no modifica el backend** existente
- Soporta múltiples estructuras de respuesta JSON (flexible)
- Los archivos descargados se nombran con el `estimation_id` del backend
- El JSON raw siempre está disponible para debugging

---

## 👨‍💻 Desarrollo

Para contribuir o modificar:

1. El código principal está en `app.py`
2. Las funciones auxiliares están organizadas por responsabilidad:
   - `check_backend_health()`: Verificación de conexión
   - `execute_estimation()`: Ejecución del POST
   - `extract_sheets_from_response()`: Extracción de hojas
   - `create_excel_from_sheets()`: Generación de Excel
   - `render_solution_profile_fallback()`: Fallback sin hojas

---

## 📄 Licencia

Parte del proyecto PoC Estimación EPM.

---

## 🆘 Soporte

Si tienes problemas, revisa:
1. Los logs de la terminal donde corre Streamlit
2. Los logs del backend FastAPI
3. La respuesta JSON raw en el tab "🔍 JSON Raw"

---

**¡Listo para estimar proyectos! 🚀**
