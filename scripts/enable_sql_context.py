"""Script para habilitar SQL Context en .env

Ejecutar:
    python scripts/enable_sql_context.py
"""

import sys
from pathlib import Path


def enable_sql_context():
    env_file = Path(".env")
    
    if not env_file.exists():
        print("[ERROR] Archivo .env no encontrado")
        return False
    
    content = env_file.read_text(encoding="utf-8")
    
    # Verificar si ya existe configuración SQL
    if "DB_ENABLED=" in content:
        # Cambiar DB_ENABLED a true
        if "DB_ENABLED=false" in content:
            new_content = content.replace("DB_ENABLED=false", "DB_ENABLED=true")
            env_file.write_text(new_content, encoding="utf-8")
            print("[OK] DB_ENABLED cambiado a true en .env")
            return True
        elif "DB_ENABLED=true" in content:
            print("[OK] DB_ENABLED ya esta en true")
            return True
        else:
            print("[WARN] DB_ENABLED tiene un valor inesperado")
            return False
    else:
        # Agregar configuración SQL completa
        sql_config = """
# ========================================
# AZURE SQL DATABASE CONFIGURATION
# ========================================
DB_ENABLED=true
DB_SERVER=serversql-coa-dev-westus-02.database.windows.net
DB_NAME=sqldb-est-proy-dev-eastus-001
DB_USER=omarmvmcoadb
DB_PASSWORD=Klj?2026#SqlCoA
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_PORT=1433
DB_TIMEOUT=30
"""
        new_content = content.rstrip() + "\n" + sql_config
        env_file.write_text(new_content, encoding="utf-8")
        print("[OK] Configuracion SQL agregada a .env con DB_ENABLED=true")
        return True


if __name__ == "__main__":
    print("="*60)
    print("Habilitando SQL Context Service")
    print("="*60)
    print()
    
    if enable_sql_context():
        print()
        print("Siguiente paso:")
        print("  python scripts\\check_sql_connection.py")
        print()
        sys.exit(0)
    else:
        print()
        print("[ERROR] No se pudo habilitar SQL Context")
        sys.exit(1)
