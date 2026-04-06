"""
Run quick PoC evaluation for 3 cases and export JSON outputs + consolidated Excel.

Usage examples:
  python scripts/run_eval_3cases.py
  python scripts/run_eval_3cases.py --backend-url http://127.0.0.1:8000 --timeout 420
  python scripts/run_eval_3cases.py --cases-file scripts/eval_cases.sample.json
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv


def default_cases() -> list[dict[str, Any]]:
    """Built-in placeholder cases; replace process_id and payloads as needed."""
    return [
        {
            "case_id": "case_01_json_ml",
            "process_id": "REEMPLAZAR_PROCESS_ID_01",
            "input_mode": "json",
            "payload": {
                "project_name": "Despliegue productivo ML para prediccion de fallas",
                "client_name": "EPM",
                "sector": "servicios_publicos",
                "business_drivers": [
                    "Reducir costos de mantenimiento",
                    "Priorizar intervenciones",
                ],
                "technical_drivers": [
                    "Automatizar pipelines",
                    "Integrar data lake",
                ],
                "constraints": ["Cumplir estandares corporativos"],
                "requirements_summary": "Llevar a produccion un modelo de ML con reentrenamiento periodico y trazabilidad.",
                "existing_systems": ["Data Lake corporativo"],
                "expected_scale": "Ejecucion periodica",
            },
        },
        {
            "case_id": "case_02_raw_text",
            "process_id": "REEMPLAZAR_PROCESS_ID_02",
            "input_mode": "raw_text",
            "payload": (
                "Se requiere modernizar una solucion analitica para prediccion de eventos operativos, "
                "pasando de notebooks exploratorios a una arquitectura productiva gobernada, con pipelines "
                "automatizados, integracion con sistemas corporativos y controles de calidad de modelo."
            ),
        },
        {
            "case_id": "case_03_json_integration",
            "process_id": "REEMPLAZAR_PROCESS_ID_03",
            "input_mode": "json",
            "payload": {
                "project_name": "Plataforma de integracion y analitica operacional",
                "client_name": "EPM",
                "sector": "servicios_publicos",
                "business_drivers": [
                    "Mejorar continuidad operativa",
                    "Reducir tiempos de respuesta",
                ],
                "technical_drivers": [
                    "Integraciones seguras entre sistemas",
                    "Orquestacion de datos y servicios",
                ],
                "constraints": ["Seguridad y cumplimiento corporativo"],
                "requirements_summary": "Construir una plataforma escalable de integracion y analitica con observabilidad y trazabilidad.",
                "existing_systems": ["Sistemas corporativos EPM"],
                "expected_scale": "Alta concurrencia y crecimiento incremental",
            },
        },
    ]


def load_cases(cases_file: str | None) -> list[dict[str, Any]]:
    if not cases_file:
        return default_cases()
    with open(cases_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("cases-file must contain a JSON array")
    return data


def build_request_body(case: dict[str, Any]) -> dict[str, Any]:
    case_id = str(case["case_id"])
    process_id = str(case["process_id"])
    input_mode = str(case.get("input_mode", "json")).lower()
    payload = case.get("payload")

    if input_mode == "raw_text":
        if not isinstance(payload, str):
            raise ValueError(f"{case_id}: raw_text payload must be a string")
        body = {
            "estimation_id": case_id,
            "raw_text": payload,
        }
    else:
        if not isinstance(payload, dict):
            raise ValueError(f"{case_id}: json payload must be an object")
        body = dict(payload)
        body["estimation_id"] = body.get("estimation_id", case_id)

    body["exclude_process_id"] = process_id
    body["exclude_process_ids"] = [process_id]
    return body


def extract_sheets(workbook_json: Any) -> dict[str, list[dict[str, Any]]]:
    if not isinstance(workbook_json, dict):
        return {}
    sheets = workbook_json.get("sheets", [])
    if isinstance(sheets, list):
        out: dict[str, list[dict[str, Any]]] = {}
        for item in sheets:
            if isinstance(item, dict) and "name" in item and "rows" in item:
                out[str(item["name"])] = item.get("rows", []) or []
        return out
    if isinstance(sheets, dict):
        return {str(k): (v if isinstance(v, list) else []) for k, v in sheets.items()}
    return {}


def truncate_text(value: Any, max_len: int = 500) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= max_len else text[:max_len] + "..."


def main() -> None:
    load_dotenv()

    parser = argparse.ArgumentParser(description="Run quick 3-case evaluation for PoC demo")
    parser.add_argument("--backend-url", default=os.getenv("BACKEND_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--endpoint", default="/poc/estimate")
    parser.add_argument("--timeout", type=int, default=360)
    parser.add_argument("--output-dir", default="outputs")
    parser.add_argument("--cases-file", default=None, help="JSON file with array of cases")
    args = parser.parse_args()

    backend_url = args.backend_url.rstrip("/")
    endpoint = args.endpoint
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cases = load_cases(args.cases_file)
    if len(cases) != 3:
        print(f"[!] Warning: expected 3 cases, got {len(cases)}")

    runs_summary_rows: list[dict[str, Any]] = []
    workbook_flat_rows: list[dict[str, Any]] = []
    curated_context_rows: list[dict[str, Any]] = []

    for case in cases:
        case_id = str(case["case_id"])
        process_id = str(case["process_id"])
        case_dir = output_dir / case_id
        case_dir.mkdir(parents=True, exist_ok=True)

        body = build_request_body(case)
        url = f"{backend_url}{endpoint}"
        print(f"[*] Running {case_id} -> exclude_process_id={process_id}")

        response_json: dict[str, Any]
        try:
            response = requests.post(url, json=body, timeout=args.timeout)
            if response.status_code == 200:
                response_json = response.json()
            else:
                response_json = {
                    "error": True,
                    "status_code": response.status_code,
                    "detail": response.text,
                }
        except Exception as e:
            response_json = {"error": True, "detail": str(e)}

        # Save full response
        response_path = case_dir / "response.json"
        response_path.write_text(json.dumps(response_json, indent=2, ensure_ascii=False), encoding="utf-8")

        curated_context = response_json.get("curated_context", [])
        workbook_json = response_json.get("workbook_json", {})

        # Save extracted artifacts
        (case_dir / "curated_context.json").write_text(
            json.dumps(curated_context, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        (case_dir / "workbook.json").write_text(
            json.dumps(workbook_json, indent=2, ensure_ascii=False), encoding="utf-8"
        )

        # Summary row
        solution_profile = response_json.get("solution_profile", {}) if isinstance(response_json, dict) else {}
        gaps = solution_profile.get("gaps", []) if isinstance(solution_profile, dict) else []
        processes_analyzed = response_json.get("processes_analyzed", [])
        warnings = response_json.get("warnings", [])

        runs_summary_rows.append(
            {
                "case_id": case_id,
                "process_id": process_id,
                "exclude_process_id": body.get("exclude_process_id"),
                "retrieval_confidence": response_json.get("retrieval_confidence"),
                "search_query_used": response_json.get("search_query_used"),
                "processes_analyzed_count": len(processes_analyzed) if isinstance(processes_analyzed, list) else 0,
                "curated_chunks_count": len(curated_context) if isinstance(curated_context, list) else 0,
                "gaps_count": len(gaps) if isinstance(gaps, list) else 0,
                "has_recommendation_bundle": bool(response_json.get("recommendation_bundle")),
                "warnings_count": len(warnings) if isinstance(warnings, list) else 0,
            }
        )

        # Workbook flatten
        sheets = extract_sheets(workbook_json)
        for sheet_name, rows in sheets.items():
            if not isinstance(rows, list):
                continue
            for row_idx, row in enumerate(rows):
                if isinstance(row, dict):
                    for field_key, field_value in row.items():
                        workbook_flat_rows.append(
                            {
                                "case_id": case_id,
                                "sheet_name": sheet_name,
                                "row_id": row_idx,
                                "field_key": str(field_key),
                                "field_value": "" if field_value is None else str(field_value),
                            }
                        )
                else:
                    workbook_flat_rows.append(
                        {
                            "case_id": case_id,
                            "sheet_name": sheet_name,
                            "row_id": row_idx,
                            "field_key": "_value",
                            "field_value": "" if row is None else str(row),
                        }
                    )

        # Curated context flatten
        if isinstance(curated_context, list):
            for chunk in curated_context:
                if not isinstance(chunk, dict):
                    continue
                curated_context_rows.append(
                    {
                        "case_id": case_id,
                        "process_id": chunk.get("process_id", ""),
                        "doc_id": chunk.get("doc_id", ""),
                        "doc_name": chunk.get("doc_name", ""),
                        "doc_type": chunk.get("doc_type", ""),
                        "chunk_id/index": chunk.get("chunk_index", ""),
                        "score": chunk.get("score", None),
                        "chunk_text": truncate_text(chunk.get("content", ""), 500),
                    }
                )

    # Consolidated Excel
    excel_path = output_dir / "eval_runs.xlsx"
    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        pd.DataFrame(runs_summary_rows).to_excel(writer, sheet_name="runs_summary", index=False)
        pd.DataFrame(workbook_flat_rows).to_excel(writer, sheet_name="workbook_flat", index=False)
        pd.DataFrame(curated_context_rows).to_excel(writer, sheet_name="curated_context_flat", index=False)

    print(f"[OK] Consolidated Excel written to: {excel_path}")
    print(f"[OK] Per-case JSON outputs written under: {output_dir}")


if __name__ == "__main__":
    main()
