"""Ejecuta consultas SELECT en Azure SQL y exporta resultados.

Uso (PowerShell):
    $env:DB_SERVER="serversql-coa-dev-westus-02.database.windows.net"
    $env:DB_NAME="sqldb-est-proy-dev-eastus-001"
    $env:DB_USER="omarmvmcoadb"
    $env:DB_PASSWORD="***"

    # Consulta directa
    .\.venv\Scripts\python.exe .\scripts\run_sql_select.py --query "SELECT TOP 10 * FROM dbo.TuTabla"

    # Consulta desde archivo SQL
    .\.venv\Scripts\python.exe .\scripts\run_sql_select.py --file .\scripts\mi_consulta.sql --format csv --out .\outputs\resultado.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecuta SELECT sobre SQL Server/Azure SQL."
    )
    parser.add_argument("--server", default=os.getenv("DB_SERVER", ""))
    parser.add_argument("--database", default=os.getenv("DB_NAME", ""))
    parser.add_argument("--user", default=os.getenv("DB_USER", ""))
    parser.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    parser.add_argument("--driver", default=os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "1433")))
    parser.add_argument("--timeout", type=int, default=int(os.getenv("DB_TIMEOUT", "30")))
    parser.add_argument("--query", help="Consulta SELECT inline")
    parser.add_argument("--file", help="Ruta a archivo .sql con la consulta")
    parser.add_argument("--format", choices=["table", "csv", "json"], default="table")
    parser.add_argument("--out", help="Archivo de salida (requerido para csv/json)")
    parser.add_argument("--max-rows", type=int, default=5000)
    return parser.parse_args()


def fail(message: str, code: int = 1) -> int:
    print(f"[ERROR] {message}")
    return code


def required(value: str, field_name: str) -> None:
    if not value:
        raise ValueError(f"Falta parámetro obligatorio: {field_name}")


def read_query(args: argparse.Namespace) -> str:
    if bool(args.query) == bool(args.file):
        raise ValueError("Debes usar exactamente uno: --query o --file.")

    if args.query:
        sql = args.query
    else:
        sql_path = Path(args.file)
        if not sql_path.exists():
            raise ValueError(f"No existe archivo SQL: {sql_path}")
        sql = sql_path.read_text(encoding="utf-8")

    return sql.strip()


def validate_select_only(sql: str) -> None:
    # Elimina comentarios simples para validar instrucción principal.
    stripped = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE).strip().lstrip("(").strip()
    if not re.match(r"(?is)^select\b|^with\b", stripped):
        raise ValueError("Solo se permiten consultas SELECT (incluye CTE con WITH).")


def connect_and_query(args: argparse.Namespace, sql: str) -> tuple[list[str], list[tuple[Any, ...]]]:
    import pyodbc

    conn_str = (
        f"DRIVER={{{args.driver}}};"
        f"SERVER={args.server},{args.port};"
        f"DATABASE={args.database};"
        f"UID={args.user};"
        f"PWD={args.password};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
        f"Connection Timeout={args.timeout};"
    )

    with pyodbc.connect(conn_str) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql)
            columns = [c[0] for c in cursor.description]
            rows = cursor.fetchmany(args.max_rows)
            return columns, rows


def print_table(columns: list[str], rows: list[tuple[Any, ...]]) -> None:
    if not rows:
        print("[OK] Consulta ejecutada. 0 filas.")
        return
    print(" | ".join(columns))
    print("-" * max(20, len(" | ".join(columns))))
    for row in rows:
        print(" | ".join("" if v is None else str(v) for v in row))
    print(f"\n[OK] Filas mostradas: {len(rows)}")


def write_csv(path: Path, columns: list[str], rows: list[tuple[Any, ...]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        writer.writerows(rows)


def write_json(path: Path, columns: list[str], rows: list[tuple[Any, ...]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [dict(zip(columns, row)) for row in rows]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def main() -> int:
    args = parse_args()
    try:
        required(args.server, "server/DB_SERVER")
        required(args.database, "database/DB_NAME")
        required(args.user, "user/DB_USER")
        required(args.password, "password/DB_PASSWORD")
        sql = read_query(args)
        validate_select_only(sql)
    except ValueError as exc:
        return fail(str(exc))

    try:
        columns, rows = connect_and_query(args, sql)
    except ImportError:
        return fail("No se encontró pyodbc. Instala con: pip install pyodbc", code=2)
    except Exception as exc:
        return fail(f"Falló la ejecución SQL: {exc}")

    if args.format == "table":
        print_table(columns, rows)
        return 0

    if not args.out:
        return fail("--out es obligatorio cuando --format es csv o json.")

    out_path = Path(args.out)
    if args.format == "csv":
        write_csv(out_path, columns, rows)
    elif args.format == "json":
        write_json(out_path, columns, rows)

    print(f"[OK] Archivo generado: {out_path.resolve()}")
    print(f"[OK] Filas exportadas: {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
