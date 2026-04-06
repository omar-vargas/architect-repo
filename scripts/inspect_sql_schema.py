"""Inspecciona el esquema de la base de datos SQL histórica.

Genera un reporte completo con:
- Listado de tablas
- Columnas, tipos de datos, nullability
- Primary Keys y Foreign Keys
- Índices
- Muestras de datos (top 5 filas por tabla)

Uso:
    # Usando variables de entorno
    $env:DB_SERVER="serversql-coa-dev-westus-02.database.windows.net"
    $env:DB_NAME="sqldb-est-proy-dev-eastus-001"
    $env:DB_USER="omarmvmcoadb"
    $env:DB_PASSWORD="***"
    python scripts/inspect_sql_schema.py

    # Con parámetros
    python scripts/inspect_sql_schema.py --output schema_report.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspecciona esquema de Azure SQL Server."
    )
    parser.add_argument("--server", default=os.getenv("DB_SERVER", ""))
    parser.add_argument("--database", default=os.getenv("DB_NAME", ""))
    parser.add_argument("--user", default=os.getenv("DB_USER", ""))
    parser.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    parser.add_argument(
        "--driver",
        default=os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
    )
    parser.add_argument("--port", type=int, default=1433)
    parser.add_argument(
        "--output",
        default="schema_inspection_report.json",
        help="Archivo de salida JSON",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=5,
        help="Número de filas de muestra por tabla",
    )
    return parser.parse_args()


def validate_required(value: str, name: str) -> None:
    if not value:
        print(f"[ERROR] Falta parámetro obligatorio: {name}")
        sys.exit(1)


def get_connection_string(args: argparse.Namespace) -> str:
    return (
        f"DRIVER={{{args.driver}}};"
        f"SERVER={args.server},{args.port};"
        f"DATABASE={args.database};"
        f"UID={args.user};"
        f"PWD={args.password};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
        "Connection Timeout=30;"
    )


def get_tables(cursor) -> list[dict[str, str]]:
    """Obtiene lista de tablas del esquema."""
    query = """
    SELECT 
        TABLE_SCHEMA,
        TABLE_NAME,
        TABLE_TYPE
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_TYPE = 'BASE TABLE'
    ORDER BY TABLE_SCHEMA, TABLE_NAME
    """
    cursor.execute(query)
    tables = []
    for row in cursor.fetchall():
        tables.append({
            "schema": row.TABLE_SCHEMA,
            "name": row.TABLE_NAME,
            "type": row.TABLE_TYPE
        })
    return tables


def get_columns(cursor, schema: str, table: str) -> list[dict[str, Any]]:
    """Obtiene columnas de una tabla."""
    query = """
    SELECT 
        COLUMN_NAME,
        DATA_TYPE,
        CHARACTER_MAXIMUM_LENGTH,
        IS_NULLABLE,
        COLUMN_DEFAULT,
        ORDINAL_POSITION
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
    ORDER BY ORDINAL_POSITION
    """
    cursor.execute(query, schema, table)
    columns = []
    for row in cursor.fetchall():
        col = {
            "name": row.COLUMN_NAME,
            "data_type": row.DATA_TYPE,
            "max_length": row.CHARACTER_MAXIMUM_LENGTH,
            "nullable": row.IS_NULLABLE == "YES",
            "default": row.COLUMN_DEFAULT,
            "position": row.ORDINAL_POSITION
        }
        columns.append(col)
    return columns


def get_primary_keys(cursor, schema: str, table: str) -> list[str]:
    """Obtiene primary keys de una tabla."""
    query = """
    SELECT COLUMN_NAME
    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
    WHERE OBJECTPROPERTY(OBJECT_ID(CONSTRAINT_SCHEMA + '.' + CONSTRAINT_NAME), 'IsPrimaryKey') = 1
    AND TABLE_SCHEMA = ? AND TABLE_NAME = ?
    ORDER BY ORDINAL_POSITION
    """
    cursor.execute(query, schema, table)
    return [row.COLUMN_NAME for row in cursor.fetchall()]


def get_foreign_keys(cursor, schema: str, table: str) -> list[dict[str, str]]:
    """Obtiene foreign keys de una tabla."""
    query = """
    SELECT 
        fk.name AS constraint_name,
        COL_NAME(fc.parent_object_id, fc.parent_column_id) AS column_name,
        OBJECT_SCHEMA_NAME(fk.referenced_object_id) AS referenced_schema,
        OBJECT_NAME(fk.referenced_object_id) AS referenced_table,
        COL_NAME(fc.referenced_object_id, fc.referenced_column_id) AS referenced_column
    FROM sys.foreign_keys fk
    INNER JOIN sys.foreign_key_columns fc ON fk.object_id = fc.constraint_object_id
    WHERE OBJECT_SCHEMA_NAME(fk.parent_object_id) = ? 
    AND OBJECT_NAME(fk.parent_object_id) = ?
    """
    cursor.execute(query, schema, table)
    fks = []
    for row in cursor.fetchall():
        fks.append({
            "constraint_name": row.constraint_name,
            "column_name": row.column_name,
            "referenced_schema": row.referenced_schema,
            "referenced_table": row.referenced_table,
            "referenced_column": row.referenced_column
        })
    return fks


def get_indexes(cursor, schema: str, table: str) -> list[dict[str, Any]]:
    """Obtiene índices de una tabla."""
    query = """
    SELECT 
        i.name AS index_name,
        i.type_desc AS index_type,
        i.is_unique,
        i.is_primary_key,
        COL_NAME(ic.object_id, ic.column_id) AS column_name
    FROM sys.indexes i
    INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
    WHERE OBJECT_SCHEMA_NAME(i.object_id) = ? 
    AND OBJECT_NAME(i.object_id) = ?
    AND i.name IS NOT NULL
    ORDER BY i.name, ic.key_ordinal
    """
    cursor.execute(query, schema, table)
    indexes_dict = {}
    for row in cursor.fetchall():
        idx_name = row.index_name
        if idx_name not in indexes_dict:
            indexes_dict[idx_name] = {
                "name": idx_name,
                "type": row.index_type,
                "is_unique": bool(row.is_unique),
                "is_primary_key": bool(row.is_primary_key),
                "columns": []
            }
        indexes_dict[idx_name]["columns"].append(row.column_name)
    return list(indexes_dict.values())


def get_sample_data(cursor, schema: str, table: str, sample_size: int) -> list[dict[str, Any]]:
    """Obtiene muestra de datos de una tabla."""
    # Usar TOP en SQL Server
    query = f"SELECT TOP {sample_size} * FROM [{schema}].[{table}]"
    try:
        cursor.execute(query)
        columns = [col[0] for col in cursor.description]
        rows = []
        for row in cursor.fetchall():
            row_dict = {}
            for i, col_name in enumerate(columns):
                value = row[i]
                # Convertir datetime a string
                if hasattr(value, 'isoformat'):
                    value = value.isoformat()
                # Convertir bytes a string
                elif isinstance(value, bytes):
                    value = f"<binary data: {len(value)} bytes>"
                row_dict[col_name] = value
            rows.append(row_dict)
        return rows
    except Exception as e:
        print(f"    [WARN] No se pudo obtener muestra de [{schema}].[{table}]: {e}")
        return []


def get_row_count(cursor, schema: str, table: str) -> int:
    """Obtiene el conteo de filas de una tabla."""
    query = f"SELECT COUNT(*) as cnt FROM [{schema}].[{table}]"
    try:
        cursor.execute(query)
        row = cursor.fetchone()
        return row.cnt if row else 0
    except Exception as e:
        print(f"    [WARN] No se pudo contar filas de [{schema}].[{table}]: {e}")
        return -1


def inspect_database(args: argparse.Namespace) -> dict[str, Any]:
    """Inspecciona completamente la base de datos."""
    try:
        import pyodbc
    except ImportError:
        print("[ERROR] No se encontró pyodbc.")
        print("Instala: pip install pyodbc")
        sys.exit(2)

    print("\n" + "="*80)
    print("INSPECCION DE ESQUEMA SQL")
    print("="*80)
    print(f"\nServidor: {args.server}")
    print(f"Base de datos: {args.database}")
    print(f"Usuario: {args.user}\n")

    conn_str = get_connection_string(args)
    
    report = {
        "metadata": {
            "server": args.server,
            "database": args.database,
            "inspection_date": datetime.utcnow().isoformat(),
            "sample_size": args.sample_size
        },
        "tables": []
    }

    try:
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            
            # Obtener tablas
            tables = get_tables(cursor)
            print(f"[OK] Encontradas {len(tables)} tablas\n")
            
            for table in tables:
                schema = table["schema"]
                name = table["name"]
                full_name = f"{schema}.{name}"
                
                print(f"[TABLA] Procesando: {full_name}")
                
                # Información de la tabla
                table_info = {
                    "schema": schema,
                    "name": name,
                    "full_name": full_name,
                    "columns": [],
                    "primary_keys": [],
                    "foreign_keys": [],
                    "indexes": [],
                    "row_count": 0,
                    "sample_data": []
                }
                
                # Columnas
                print(f"  - Obteniendo columnas...")
                table_info["columns"] = get_columns(cursor, schema, name)
                print(f"    [OK] {len(table_info['columns'])} columnas")
                
                # Primary Keys
                print(f"  - Obteniendo primary keys...")
                table_info["primary_keys"] = get_primary_keys(cursor, schema, name)
                if table_info["primary_keys"]:
                    print(f"    [OK] PK: {', '.join(table_info['primary_keys'])}")
                
                # Foreign Keys
                print(f"  - Obteniendo foreign keys...")
                table_info["foreign_keys"] = get_foreign_keys(cursor, schema, name)
                if table_info["foreign_keys"]:
                    print(f"    [OK] {len(table_info['foreign_keys'])} FKs")
                
                # Índices
                print(f"  - Obteniendo índices...")
                table_info["indexes"] = get_indexes(cursor, schema, name)
                print(f"    [OK] {len(table_info['indexes'])} índices")
                
                # Row count
                print(f"  - Contando filas...")
                table_info["row_count"] = get_row_count(cursor, schema, name)
                print(f"    [OK] {table_info['row_count']:,} filas")
                
                # Sample data
                print(f"  - Obteniendo muestra de datos...")
                table_info["sample_data"] = get_sample_data(cursor, schema, name, args.sample_size)
                print(f"    [OK] {len(table_info['sample_data'])} filas de muestra\n")
                
                report["tables"].append(table_info)
            
            print("="*80)
            print("[OK] Inspección completada exitosamente")
            return report
            
    except Exception as e:
        print(f"\n[ERROR] Falló la inspección: {e}")
        sys.exit(1)


def save_report(report: dict[str, Any], output_path: str) -> None:
    """Guarda el reporte en JSON."""
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n[OK] Reporte guardado en: {output_file.absolute()}")


def print_summary(report: dict[str, Any]) -> None:
    """Imprime resumen del reporte."""
    print("\n" + "="*80)
    print("RESUMEN DEL ESQUEMA")
    print("="*80 + "\n")
    
    total_tables = len(report["tables"])
    total_columns = sum(len(t["columns"]) for t in report["tables"])
    total_fks = sum(len(t["foreign_keys"]) for t in report["tables"])
    total_rows = sum(t["row_count"] for t in report["tables"] if t["row_count"] >= 0)
    
    print(f"Total de tablas: {total_tables}")
    print(f"Total de columnas: {total_columns}")
    print(f"Total de foreign keys: {total_fks}")
    print(f"Total de filas: {total_rows:,}")
    
    print("\n[TABLAS] Tablas encontradas:\n")
    for table in report["tables"]:
        pk_info = f" [PK: {', '.join(table['primary_keys'])}]" if table['primary_keys'] else ""
        fk_count = f" ({len(table['foreign_keys'])} FKs)" if table['foreign_keys'] else ""
        print(f"  - {table['full_name']:<40} {table['row_count']:>10,} filas{pk_info}{fk_count}")
    
    # Mostrar relaciones FK
    print("\n[RELACIONES] Foreign Keys:\n")
    for table in report["tables"]:
        if table["foreign_keys"]:
            for fk in table["foreign_keys"]:
                print(f"  {table['full_name']}.{fk['column_name']} -> {fk['referenced_schema']}.{fk['referenced_table']}.{fk['referenced_column']}")


def main() -> int:
    args = parse_args()
    
    validate_required(args.server, "server/DB_SERVER")
    validate_required(args.database, "database/DB_NAME")
    validate_required(args.user, "user/DB_USER")
    validate_required(args.password, "password/DB_PASSWORD")
    
    # Inspeccionar base de datos
    report = inspect_database(args)
    
    # Guardar reporte
    save_report(report, args.output)
    
    # Imprimir resumen
    print_summary(report)
    
    print("\n[OK] Inspeccion completa!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
