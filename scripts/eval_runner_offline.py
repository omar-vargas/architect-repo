"""Offline evaluation runner for 3 PoC demo cases.

Runs cases against the same estimation flow used by POST /poc/estimate
and exports per-run JSON artifacts plus a consolidated Excel workbook.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import HTTPException

from src.api.models import EstimateRequest
from src.api.routes.poc_estimation import estimate
from src.config.settings import Settings


WB_TARGET_TABS = [
    "WB_1_InfoGeneral",
    "WB_2_Tecnico",
    "WB_3_Arquitectura",
    "WB_4_Infraestructura",
    "WB_5_Datos",
    "WB_6_Riesgos",
    "WB_7_Esfuerzo",
]


@dataclass
class CaseInput:
    run_id: str
    mode: str  # raw_text | json
    request: dict[str, Any]


def _stable_row_hash(row: dict[str, Any]) -> str:
    canonical = json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def _truncate_text(value: Any, limit: int = 1000) -> str:
    text = "" if value is None else str(value)
    return text if len(text) <= limit else text[:limit] + "..."


def _load_cases_json(path: Path) -> list[CaseInput]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("cases.json must contain a list")
    out: list[CaseInput] = []
    for idx, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Case #{idx} must be an object")
        run_id = str(item.get("run_id") or f"run_{idx:03d}")
        mode = str(item.get("mode") or "json").strip().lower()
        request = item.get("request", {})
        if not isinstance(request, dict):
            raise ValueError(f"Case {run_id}: 'request' must be an object")
        out.append(CaseInput(run_id=run_id, mode=mode, request=request))
    return out


def _load_cases_csv(path: Path) -> list[CaseInput]:
    out: list[CaseInput] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            run_id = (row.get("run_id") or f"run_{idx:03d}").strip()
            mode = (row.get("mode") or "json").strip().lower()
            request_json = (row.get("request_json") or "").strip()
            if request_json:
                request = json.loads(request_json)
            else:
                request = {}
                if row.get("estimation_id"):
                    request["estimation_id"] = row["estimation_id"]
                if row.get("raw_text"):
                    request["raw_text"] = row["raw_text"]
            if not isinstance(request, dict):
                raise ValueError(f"Case {run_id}: request_json must parse to object")
            out.append(CaseInput(run_id=run_id, mode=mode, request=request))
    return out


def load_cases(cases_file: Path) -> list[CaseInput]:
    suffix = cases_file.suffix.lower()
    if suffix == ".json":
        return _load_cases_json(cases_file)
    if suffix == ".csv":
        return _load_cases_csv(cases_file)
    raise ValueError("cases file must be .json or .csv")


def _extract_workbook_sheets(workbook_json: Any) -> list[dict[str, Any]]:
    if not isinstance(workbook_json, dict):
        return []
    sheets = workbook_json.get("sheets", [])
    if not isinstance(sheets, list):
        return []
    return [s for s in sheets if isinstance(s, dict)]


def _normalize_request(case: CaseInput) -> dict[str, Any]:
    req = dict(case.request)
    req.setdefault("estimation_id", case.run_id)
    return req


async def _run_single_case(case: CaseInput) -> tuple[dict[str, Any], dict[str, Any]]:
    req_payload = _normalize_request(case)
    request_model = EstimateRequest(**req_payload)

    try:
        response = await estimate(request_model)
        response_dict = response.model_dump()
    except HTTPException as http_err:
        response_dict = {
            "error": True,
            "status_code": http_err.status_code,
            "detail": http_err.detail,
        }
    except Exception as exc:
        response_dict = {
            "error": True,
            "status_code": None,
            "detail": str(exc),
        }

    settings = Settings()
    meta = {
        "run_id": case.run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "flags": {
            "mode": case.mode,
            "exclude_process_id": req_payload.get("exclude_process_id"),
            "exclude_process_ids": req_payload.get("exclude_process_ids", []),
            "enable_dual_recommendation": settings.app.enable_dual_recommendation,
        },
        "indice_consultado": settings.azure_search.index_name,
        "indices_usados": {
            "fase_a": settings.azure_search.index_name,
            "fase_b": settings.azure_search.index_name,
            "fase_c_global_solutions": settings.azure_search.extra_indices.get("global_soluciones", "coa-soluciones-dev"),
            "fase_c_patterns_catalog": settings.azure_search.extra_indices.get("patterns_catalog", "patterns-catalog"),
        },
        "query_used": response_dict.get("search_query_used"),
        "processes_analyzed": response_dict.get("processes_analyzed", []),
        "retrieval_confidence": response_dict.get("retrieval_confidence"),
    }
    return response_dict, meta


async def main() -> None:
    parser = argparse.ArgumentParser(description="Offline PoC evaluation runner (3 cases)")
    parser.add_argument("--cases", required=True, help="Path to cases.json or cases.csv")
    parser.add_argument("--runs-dir", default="runs", help="Output directory for run artifacts")
    args = parser.parse_args()

    cases_path = Path(args.cases).resolve()
    runs_dir = Path(args.runs_dir).resolve()
    runs_dir.mkdir(parents=True, exist_ok=True)

    cases = load_cases(cases_path)
    if len(cases) != 3:
        print(f"[WARN] Expected 3 cases, found {len(cases)}. Runner will proceed.")

    runs_rows: list[dict[str, Any]] = []
    context_rows: list[dict[str, Any]] = []
    wb_rows_by_tab: dict[str, list[dict[str, Any]]] = {tab: [] for tab in WB_TARGET_TABS}

    for case in cases:
        print(f"[*] Running {case.run_id} ({case.mode})")
        response_dict, meta = await _run_single_case(case)

        run_dir = runs_dir / case.run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        response_path = run_dir / "response.json"
        workbook_path = run_dir / "workbook.json"
        curated_path = run_dir / "curated_context.json"
        meta_path = run_dir / "meta.json"

        workbook_json = response_dict.get("workbook_json", {}) if isinstance(response_dict, dict) else {}
        curated_context = response_dict.get("curated_context", []) if isinstance(response_dict, dict) else []

        response_path.write_text(json.dumps(response_dict, indent=2, ensure_ascii=False), encoding="utf-8")
        workbook_path.write_text(json.dumps(workbook_json, indent=2, ensure_ascii=False), encoding="utf-8")
        curated_path.write_text(json.dumps(curated_context, indent=2, ensure_ascii=False), encoding="utf-8")
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

        warnings = response_dict.get("warnings", []) if isinstance(response_dict, dict) else []
        indices_used = meta.get("indices_usados", {})
        indices_used_text = ", ".join(f"{k}:{v}" for k, v in indices_used.items())
        runs_rows.append(
            {
                "run_id": case.run_id,
                "estimation_id": response_dict.get("estimation_id"),
                "modo": case.mode,
                "indices_usados": indices_used_text,
                "retrieval_confidence": response_dict.get("retrieval_confidence"),
                "#chunks_curated": len(curated_context) if isinstance(curated_context, list) else 0,
                "#processes_analyzed": len(response_dict.get("processes_analyzed", []))
                if isinstance(response_dict.get("processes_analyzed", []), list)
                else 0,
                "warnings": "; ".join(str(x) for x in warnings) if isinstance(warnings, list) else str(warnings),
            }
        )

        if isinstance(curated_context, list):
            for chunk in curated_context:
                if not isinstance(chunk, dict):
                    continue
                context_rows.append(
                    {
                        "run_id": case.run_id,
                        "process_id": chunk.get("process_id"),
                        "doc_id": chunk.get("doc_id"),
                        "doc_type": chunk.get("doc_type"),
                        "chunk_index": chunk.get("chunk_index"),
                        "score": chunk.get("score"),
                        "content": _truncate_text(chunk.get("content"), 1000),
                    }
                )

        sheets = _extract_workbook_sheets(workbook_json)
        for tab_idx, tab_name in enumerate(WB_TARGET_TABS):
            rows = []
            if tab_idx < len(sheets):
                rows = sheets[tab_idx].get("rows", []) if isinstance(sheets[tab_idx], dict) else []
            if not isinstance(rows, list):
                rows = []
            for row in rows:
                if isinstance(row, dict):
                    base = dict(row)
                else:
                    base = {"_value": row}
                row_hash = _stable_row_hash(base)
                base["run_id"] = case.run_id
                base["row_hash"] = row_hash
                wb_rows_by_tab[tab_name].append(base)

    eval_excel_path = runs_dir / "eval_runs.xlsx"
    with pd.ExcelWriter(eval_excel_path, engine="openpyxl") as writer:
        pd.DataFrame(runs_rows).to_excel(writer, sheet_name="RUNS", index=False)
        pd.DataFrame(context_rows).to_excel(writer, sheet_name="CONTEXT", index=False)
        for tab in WB_TARGET_TABS:
            pd.DataFrame(wb_rows_by_tab[tab]).to_excel(writer, sheet_name=tab, index=False)

    print(f"[OK] Evaluation workbook generated: {eval_excel_path}")


if __name__ == "__main__":
    asyncio.run(main())
