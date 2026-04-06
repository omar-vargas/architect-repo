# Configuración SQL para contexto histórico

## Variables de entorno SQL

Agregar las siguientes variables al archivo `.env`:

```bash
# ========================================
# AZURE SQL DATABASE CONFIGURATION
# ========================================
# Enable historical SQL context service
DB_ENABLED=false
DB_SERVER=serversql-coa-dev-westus-02.database.windows.net
DB_NAME=sqldb-est-proy-dev-eastus-001
DB_USER=omarmvmcoadb
DB_PASSWORD=Klj?2026#SqlCoA
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_PORT=1433
DB_TIMEOUT=30
```

## Habilitar el servicio

Para habilitar el servicio de contexto histórico SQL, cambiar:

```bash
DB_ENABLED=true
```

## Notas

- El servicio está deshabilitado por defecto (`DB_ENABLED=false`)
- Si la base de datos no está disponible o no hay matches, el sistema continúa funcionando normalmente
- El contexto histórico complementa (no reemplaza) el contexto RAG existente
- Se recomienda probar primero la conexión ejecutando `scripts/check_sql_connection.py`
- Las variables de entorno son las mismas que usa `scripts/run_sql_select.py` (DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD)

