"""
Script para verificar la configuracion SQL en el sistema.

Verifica:
1. Variables de entorno SQL
2. Si SQL esta habilitado en settings
3. Si el servicio SQL esta registrado en el contenedor

Uso:
    python scripts/check_sql_config.py
"""

import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.container import get_container
from src.services.historical_sql_context_service import HistoricalSQLContextService
from src.infrastructure.sql_client import SQLClient

def main():
    print("=" * 80)
    print("DIAGNOSTICO DE CONFIGURACION SQL")
    print("=" * 80)
    print()
    
    # 1. Verificar settings
    print("PASO 1: Verificar Settings")
    print("-" * 80)
    container = get_container()
    settings = container.settings
    
    print("  [OK] Settings cargados correctamente")
    print()
    
    # 2. Verificar SQL settings
    print("PASO 2: Verificar SQL Settings")
    print("-" * 80)
    
    if not hasattr(settings, 'sql'):
        print("  [ERROR] settings.sql NO EXISTE")
        print("  Solucion: Verificar que SQLSettings este definido en settings.py")
        return
    
    print("  [OK] settings.sql existe")
    print()
    
    # 3. Verificar si SQL esta habilitado
    print("PASO 3: Verificar si SQL esta HABILITADO")
    print("-" * 80)
    print(f"  DB_ENABLED = {settings.sql.enabled}")
    
    if not settings.sql.enabled:
        print("  [ERROR] SQL esta DESHABILITADO")
        print()
        print("  Solucion:")
        print("    1. Abre el archivo .env")
        print("    2. Busca la linea DB_ENABLED")
        print("    3. Cambiala a: DB_ENABLED=true")
        print("    4. Guarda el archivo")
        print("    5. Reinicia el backend")
        print()
        print("  Si la linea DB_ENABLED no existe, agregala:")
        print()
        print("    # SQL Database Configuration")
        print("    DB_ENABLED=true")
        print(f"    DB_SERVER={settings.sql.server}")
        print(f"    DB_NAME={settings.sql.name}")
        print(f"    DB_USER={settings.sql.user}")
        print("    DB_PASSWORD=<tu_password>")
        print("    DB_DRIVER=ODBC Driver 18 for SQL Server")
        print("    DB_PORT=1433")
        print("    DB_TIMEOUT=30")
        return
    
    print("  [OK] SQL esta HABILITADO")
    print()
    
    # 4. Verificar credenciales SQL
    print("PASO 4: Verificar Credenciales SQL")
    print("-" * 80)
    print(f"  DB_SERVER   = {settings.sql.server}")
    print(f"  DB_NAME     = {settings.sql.name}")
    print(f"  DB_USER     = {settings.sql.user}")
    print(f"  DB_PASSWORD = {'*' * len(settings.sql.password) if settings.sql.password else '<VACIO>'}")
    print(f"  DB_DRIVER   = {settings.sql.driver}")
    print(f"  DB_PORT     = {settings.sql.port}")
    print(f"  DB_TIMEOUT  = {settings.sql.timeout}")
    print()
    
    if not settings.sql.server:
        print("  [ERROR] DB_SERVER esta vacio")
        return
    if not settings.sql.name:
        print("  [ERROR] DB_NAME esta vacio")
        return
    if not settings.sql.user:
        print("  [ERROR] DB_USER esta vacio")
        return
    if not settings.sql.password:
        print("  [ERROR] DB_PASSWORD esta vacio")
        return
    
    print("  [OK] Credenciales SQL configuradas correctamente")
    print()
    
    # 5. Verificar si SQLClient esta registrado
    print("PASO 5: Verificar Registro de SQLClient en Container")
    print("-" * 80)
    try:
        sql_client = container.get(SQLClient)
        print("  [OK] SQLClient esta REGISTRADO en el container")
        print(f"     Tipo: {type(sql_client)}")
    except KeyError:
        print("  [ERROR] SQLClient NO esta registrado en el container")
        print()
        print("  Posibles causas:")
        print("    1. El archivo aaa_sql_services_registry.py no se esta cargando")
        print("    2. El metodo register_sql_client() no se esta ejecutando")
        print("    3. Hay un error en el registro")
        print()
        print("  Verificar logs de inicio del backend para:")
        print("    - 'Registered SQLClient for ...'")
        return
    print()
    
    # 6. Verificar si HistoricalSQLContextService esta registrado
    print("PASO 6: Verificar Registro de HistoricalSQLContextService")
    print("-" * 80)
    try:
        historical_service = container.get(HistoricalSQLContextService)
        print("  [OK] HistoricalSQLContextService esta REGISTRADO en el container")
        print(f"     Tipo: {type(historical_service)}")
    except KeyError:
        print("  [ERROR] HistoricalSQLContextService NO esta registrado en el container")
        print()
        print("  Posibles causas:")
        print("    1. SQLClient no esta registrado (prerequisito)")
        print("    2. El metodo register_historical_context_service() no se esta ejecutando")
        print("    3. Hay un error en el registro")
        print()
        print("  Verificar logs de inicio del backend para:")
        print("    - 'Registered HistoricalSQLContextService'")
        return
    print()
    
    # 7. Resumen
    print("=" * 80)
    print("RESUMEN")
    print("=" * 80)
    print("  [OK] SQL esta configurado correctamente")
    print("  [OK] SQLClient esta registrado")
    print("  [OK] HistoricalSQLContextService esta registrado")
    print()
    print("El sistema deberia funcionar correctamente.")
    print("Si aun ves el error, verifica:")
    print("  1. Que el backend este reiniciado despues de los cambios")
    print("  2. Los logs de inicio del backend")
    print("  3. Que agents_registry.py este pasando historical_sql_service al agente")


if __name__ == "__main__":
    main()
