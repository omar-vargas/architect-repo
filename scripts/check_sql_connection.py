"""Script rápido para verificar conexión SQL antes de iniciar el backend.

Ejecutar:
    python scripts/check_sql_connection.py
"""

import asyncio
import sys
from pathlib import Path

# Agregar src al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config.settings import Settings
from src.infrastructure.sql_client import SQLClient, SQLSettings


async def main() -> int:
    print("="*60)
    print("Verificando conexión SQL Azure")
    print("="*60)
    
    try:
        settings = Settings.load()
    except Exception as e:
        print(f"[ERROR] No se pudo cargar configuración: {e}")
        return 1
    
    if not settings.sql.enabled:
        print("[INFO] SQL deshabilitado (DB_ENABLED=false)")
        print("[ACCION] Cambia DB_ENABLED=true en .env para habilitar")
        return 0
    
    print(f"[INFO] SQL habilitado")
    print(f"[INFO] Servidor: {settings.sql.server}")
    print(f"[INFO] Base de datos: {settings.sql.name}")
    print(f"[INFO] Usuario: {settings.sql.user}")
    print()
    
    sql_settings = SQLSettings(
        server=settings.sql.server,
        name=settings.sql.name,
        user=settings.sql.user,
        password=settings.sql.password,
        driver=settings.sql.driver,
        port=settings.sql.port,
        timeout=settings.sql.timeout,
    )
    
    client = SQLClient(settings=sql_settings)
    
    print("[TEST] Probando conexión...")
    try:
        result = await client.test_connection()
        if result:
            print("[OK] Conexion SQL exitosa")
            print()
            
            # Probar query simple
            print("[TEST] Verificando tablas...")
            query = """
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
            """
            
            tables = await client.execute_query(query)
            if tables:
                print(f"[OK] Se encontraron {len(tables)} tablas:")
                for table in tables:
                    print(f"  - {table.get('TABLE_NAME', 'N/A')}")
                print()
                
                # Verificar tabla projects
                if any(t.get('TABLE_NAME') == 'projects' for t in tables):
                    print("[TEST] Contando proyectos...")
                    count_query = "SELECT COUNT(*) as total FROM dbo.projects"
                    count_result = await client.execute_query(count_query)
                    if count_result:
                        total = count_result[0].get('total', 0)
                        print(f"[OK] Tabla 'projects' tiene {total} proyectos")
                        print()
                        
                        if total > 0:
                            print("[TEST] Muestra de proyectos:")
                            sample_query = """
                            SELECT TOP 5 
                                project_id,
                                client_name,
                                project_name,
                                sector
                            FROM dbo.projects
                            ORDER BY project_id
                            """
                            samples = await client.execute_query(sample_query)
                            if samples:
                                for proj in samples:
                                    print(f"  - ID: {proj.get('project_id')} | "
                                          f"Cliente: {proj.get('client_name', 'N/A')[:30]} | "
                                          f"Proyecto: {proj.get('project_name', 'N/A')[:40]}")
                                print()
                else:
                    print("[WARN] No se encontro tabla 'projects'")
                    print("[INFO] Asegurate de que el esquema SQL este creado")
                    print()
            
            print("="*60)
            print("[OK] Sistema listo para usar SQL Context")
            print("="*60)
            print()
            print("Puedes iniciar el backend ahora:")
            print("  python -m uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000")
            print()
            return 0
        else:
            print("[ERROR] Conexion SQL fallo")
            print()
            print("Posibles causas:")
            print("  1. Firewall de Azure SQL bloqueando tu IP")
            print("  2. Credenciales incorrectas")
            print("  3. Servidor no disponible")
            print()
            return 1
    
    except Exception as e:
        print(f"[ERROR] {e}")
        print()
        print("El backend funcionara sin SQL context.")
        print("Revisa la configuracion en .env")
        print()
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
