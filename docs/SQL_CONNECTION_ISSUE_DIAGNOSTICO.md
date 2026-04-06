# Diagnóstico: Problema de Conexión SQL y Contexto Histórico No Disponible

## 🔴 PROBLEMA PRINCIPAL

Cuando ejecutas el endpoint `/poc/estimate` con este payload:

```json
{
  "project_name": "Despliegue productivo de modelo ML para predicción de fallas",
  "client_name": "Cliente Ejemplo",
  "sector": "tecnologia",
  ...
}
```

El sistema muestra:

```
[SQL CONTEXT] No historical context available
```

## 🔍 CAUSA RAÍZ IDENTIFICADA

### 1. **TIMEOUT DE CONEXIÓN SQL**

La conexión a la base de datos SQL está fallando con este error:

```
SQL connection failed: ('08001', '[08001] [Microsoft][ODBC Driver 18 for SQL Server]TCP Provider: Timeout error [258]
```

**Esto significa que:**
- ✅ SQL está HABILITADO en tu configuración (`DB_ENABLED=true`)
- ✅ Las credenciales están configuradas
- ❌ **La conexión a la base de datos NO se puede establecer** (timeout después de 30 segundos)

### 2. **Razones Posibles del Timeout**

| Causa | Descripción | Solución |
|-------|-------------|----------|
| **Firewall Azure** | El servidor SQL no permite conexiones desde tu IP | Agregar tu IP en el Firewall de Azure SQL |
| **Red corporativa** | Tu red corporativa bloquea el puerto 1433 | Conectar desde una red permitida o VPN |
| **Servidor offline** | El servidor SQL está detenido o no responde | Verificar en Azure Portal que el servidor esté activo |
| **Timeout muy corto** | 30 segundos puede ser insuficiente | Aumentar `DB_TIMEOUT` en .env |

### 3. **Cómo el Sistema Maneja el Error**

El código está diseñado para ser **robusto** y continuar funcionando aunque SQL no esté disponible:

```python
# En solution_classification_agent.py

async def _get_historical_sql_context(self, state: ProjectEstimationState):
    if not self._historical_sql_service:
        # ❌ Caso 1: Servicio no configurado
        logger.warning("Historical SQL service NOT configured")
        return None
    
    try:
        # Intenta conectar y buscar proyectos
        historical_context = await self._historical_sql_service.get_context(...)
        
        if historical_context.found:
            # ✅ Caso 2: Proyectos encontrados
            return historical_context
        else:
            # ⚠️ Caso 3: No se encontraron proyectos similares
            logger.info("No similar projects found")
            return None
    
    except Exception as e:
        # ❌ Caso 4: Error de conexión (TU CASO)
        logger.warning(f"Failed to retrieve historical context: {e}")
        return None  # Sistema continúa sin contexto SQL
```

**En tu caso:** El sistema está cayendo en **Caso 4** (error de conexión), por eso ves `"No historical context available"`.

## ✅ SOLUCIONES

### Solución 1: **Configurar Firewall de Azure SQL** (Recomendado)

1. Ve al **Azure Portal**
2. Navega a tu servidor SQL: `serversql-coa-dev-westus-02`
3. Ve a **"Networking"** o **"Firewall and virtual networks"**
4. Agrega una regla con tu IP pública actual:
   - Nombre: `Mi IP Local`
   - Start IP: `<tu_ip_publica>`
   - End IP: `<tu_ip_publica>`
5. Haz clic en **"Save"**
6. Reinicia el backend y prueba de nuevo

**Para obtener tu IP pública:**
```powershell
# En PowerShell
curl ifconfig.me
```

O visita: https://whatismyipaddress.com/

### Solución 2: **Aumentar el Timeout** (Si el problema es lentitud de red)

En tu archivo `.env`, agrega o modifica:

```env
DB_TIMEOUT=120  # Aumentar de 30 a 120 segundos
```

Reinicia el backend.

### Solución 3: **Verificar que el Servidor SQL Esté Activo**

En Azure Portal:
1. Ve a tu servidor SQL
2. Verifica que el estado sea **"Online"**
3. Verifica que la base de datos `sqldb-est-proy-dev-eastus-001` exista y esté activa

### Solución 4: **Usar VPN Corporativa** (Si tu red bloquea el puerto 1433)

Si estás en una red corporativa, es posible que bloqueen el puerto 1433. Conecta a la VPN de tu empresa y prueba de nuevo.

### Solución 5: **Deshabilitar SQL Temporalmente** (Para probar el resto del sistema)

Si quieres probar el sistema sin SQL, desactiva el servicio en `.env`:

```env
DB_ENABLED=false  # Cambiar a false
```

El sistema funcionará normalmente usando solo el contexto RAG de Azure Search.

## 🛠️ CÓMO DIAGNOSTICAR

### Paso 1: Verificar Conexión SQL

Ejecuta el script de diagnóstico (después de configurar el firewall):

```bash
python scripts/test_sql_data_availability.py
```

**Salida esperada si funciona:**
```
✅ SQL está HABILITADO
✅ Total de proyectos en la tabla: 45
✅ Se encontraron 10 proyectos de muestra:
  [1] ID=1, Cliente='EPM', Proyecto='Alterna Angular', Process='Alterna Angular'
  ...
```

**Salida si falla (tu caso actual):**
```
❌ Error al ejecutar queries: TCP Provider: Timeout error [258]
```

### Paso 2: Probar Matching con Input Real

Una vez que la conexión funcione, ejecuta:

```bash
python scripts/test_sql_matching.py
```

Verás exactamente qué proyectos se encuentran con tu input.

## 📋 CHECKLIST DE VERIFICACIÓN

- [ ] **Paso 1:** Verificar que `DB_ENABLED=true` en `.env`
- [ ] **Paso 2:** Verificar credenciales en `.env`:
  - `DB_SERVER=serversql-coa-dev-westus-02.database.windows.net`
  - `DB_NAME=sqldb-est-proy-dev-eastus-001`
  - `DB_USER=omarmvmcoadb`
  - `DB_PASSWORD=Klj?2026#SqlCoA`
- [ ] **Paso 3:** Agregar tu IP al Firewall de Azure SQL
- [ ] **Paso 4:** Ejecutar `python scripts/test_sql_data_availability.py`
- [ ] **Paso 5:** Si funciona, reiniciar backend y probar `/poc/estimate`
- [ ] **Paso 6:** Revisar logs del backend para ver:
  - `[SQL CONTEXT] 🔍 Iniciando búsqueda de proyectos similares...`
  - `[SQL CONTEXT] ✅ Found X similar projects`

## 🎯 RESUMEN

**¿Por qué sale "No historical context available"?**
- Porque la conexión a SQL Database está fallando por **timeout** (no puede conectarse al servidor)

**¿Es un error del código?**
- ❌ No. El código está bien diseñado y maneja el error correctamente

**¿Es un problema de configuración?**
- ✅ **Sí**. Muy probablemente el **Firewall de Azure SQL** no permite tu IP

**¿Qué hacer?**
1. Agregar tu IP al Firewall de Azure SQL (Solución 1)
2. Ejecutar `test_sql_data_availability.py` para verificar
3. Reiniciar backend
4. Probar endpoint `/poc/estimate` de nuevo
5. Verificar logs: deberías ver `[SQL CONTEXT] ✅ Found X similar projects`

**¿El sistema funciona sin SQL?**
- ✅ **Sí**. El sistema continúa funcionando normalmente usando solo el contexto RAG de Azure Search. SQL es **opcional** para enriquecer las estimaciones.

## 📊 LOGS DETALLADOS AGREGADOS

Ahora el sistema incluye logging muy detallado para diagnosticar problemas de SQL:

```
[SQL CONTEXT] 🔍 Iniciando búsqueda de proyectos similares...
  📝 Input búsqueda:
     - Cliente: 'Cliente Ejemplo'
     - Proyecto: 'Despliegue productivo de modelo ML para predicción de fallas'
     - Top K: 3
     - Min Similarity: 0.3

[SQL CONTEXT] 📊 Resultado de búsqueda:
  - Found: False
  - Matched projects count: 0
  - Match strategy used: none

[SQL CONTEXT] ⚠️ NO se encontraron proyectos similares. Razones posibles:
  1. No hay proyectos en la tabla 'Project' de la base de datos SQL
  2. Ningún proyecto coincide con:
     - ClientName = 'Cliente Ejemplo'
     - ProjectName = 'Despliegue productivo de modelo ML para predicción de fallas'
     - Process (columna Process)
  3. Similarity scores < 0.3 (threshold mínimo)
  4. Revisar si la tabla 'Project' está poblada con datos
```

Si hay error de conexión, verás:

```
[SQL CONTEXT] ❌ Failed to retrieve historical context: TCP Provider: Timeout error [258]
Posibles causas del error:
  1. Conexión a SQL Database falló
  2. Credenciales incorrectas (DB_USER, DB_PASSWORD)
  3. Tabla 'Project' no existe o no tiene datos
  4. Timeout de conexión (ajustar DB_TIMEOUT)
```

---

**Próximo paso:** Configurar el Firewall de Azure SQL con tu IP y reintentar.
