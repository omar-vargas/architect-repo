"""Ensamblado de variables para el prompt de SolutionClassificationAgent."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from src.agents.solution_classification_workbook import (
    build_business_context_block,
    truncate_content,
)
from src.domain.state.project_estimation_state import ProjectEstimationState


def build_curated_context_summary(
    curated_chunks: list[dict[str, Any]],
    *,
    max_items: int = 10,
    max_chars: int = 600,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for i, chunk in enumerate(curated_chunks[:max_items], 1):
        out.append(
            {
                "evidence_num": i,
                "process_id": chunk["process_id"],
                "doc_type": chunk["doc_type"],
                "score": round(chunk["score"], 3),
                "content": truncate_content(chunk["content"], max_chars=max_chars),
            }
        )
    return out


def build_priors_payload(state: ProjectEstimationState) -> dict[str, Any]:
    priors_payload: dict[str, Any] = {
        "recommended_pattern": None,
        "similar_solutions": [],
    }
    if isinstance(state.recommendation_bundle, dict):
        recommended = state.recommendation_bundle.get("recommended_pattern")
        similar = state.recommendation_bundle.get("similar_solutions", [])
        if isinstance(recommended, dict) and recommended:
            priors_payload["recommended_pattern"] = {
                "pattern_id": recommended.get("pattern_id"),
                "pattern_name": recommended.get("pattern_name"),
                "confidence": recommended.get("confidence"),
                "rationale": recommended.get("rationale"),
            }
        if isinstance(similar, list):
            priors_payload["similar_solutions"] = [
                {
                    "solution_id": s.get("solution_id"),
                    "process_id": s.get("process_id"),
                    "score": s.get("score"),
                    "summary": truncate_content(str(s.get("summary", "")), max_chars=300),
                }
                for s in similar[:5]
                if isinstance(s, dict)
            ]
    return priors_payload


def build_historical_context_section(
    historical_context: Any,
    prompt_config: dict[str, str],
) -> str:
    if historical_context and getattr(historical_context, "found", False):
        historical_text = historical_context.to_prompt_context()
        return prompt_config["historical_context_section_template"].format(
            historical_text=historical_text
        )
    return ""


def build_business_context_vars(ctx: Any) -> dict[str, str]:
    business_drivers_csv = (
        ", ".join(ctx.business_drivers) if ctx.business_drivers else "No especificado"
    )
    technical_drivers_csv = (
        ", ".join(ctx.technical_drivers) if ctx.technical_drivers else "No especificado"
    )
    constraints_csv = ", ".join(ctx.constraints) if ctx.constraints else "No especificado"
    existing_systems_csv = (
        ", ".join(ctx.existing_systems) if ctx.existing_systems else "Ninguno"
    )
    business_context_block = build_business_context_block(ctx.business_context)
    return {
        "business_drivers_csv": business_drivers_csv,
        "technical_drivers_csv": technical_drivers_csv,
        "constraints_csv": constraints_csv,
        "existing_systems_csv": existing_systems_csv,
        "business_context_block": business_context_block,
    }


async def build_classification_prompts(
    state: ProjectEstimationState,
    prompt_config: dict[str, str],
    fase_b: Any,
    logger: Any,
) -> tuple[str, str]:
    """system_prompt, user_prompt."""
    ctx = state.project_context
    if ctx is None:
        raise ValueError("project_context is required for solution classification")

    logger.info("=== FASE B: Building Curated Context ===")
    curated_chunks = await fase_b.build_curated_context(
        state, candidate_pool_top_k=40, final_top_k=12, min_chunk_distance=8
    )

    historical_context = await fase_b.get_historical_sql_context(state)
    if historical_context and historical_context.found:
        state.historical_sql_context = historical_context.model_dump()
        logger.info("[SQL CONTEXT] Historical context will be included in prompt")
    else:
        logger.info("[SQL CONTEXT] No historical context available")

    logger.info("FASE B: Curated context built with %s chunks", len(curated_chunks))

    system_prompt = prompt_config["system_prompt"]
    curated_context_summary = build_curated_context_summary(curated_chunks)
    priors_payload = build_priors_payload(state)
    today_date = datetime.utcnow().strftime("%Y-%m-%d")
    historical_context_section = build_historical_context_section(
        historical_context, prompt_config
    )
    business_vars = build_business_context_vars(ctx)
    priors_payload_json = json.dumps(priors_payload, indent=2, ensure_ascii=False)
    curated_context_summary_json = json.dumps(
        curated_context_summary, indent=2, ensure_ascii=False
    )

    try:
        user_prompt = prompt_config["user_prompt_template"].format(
            project_name=ctx.project_name,
            client_name=ctx.client_name,
            sector=ctx.sector,
            business_drivers_csv=business_vars["business_drivers_csv"],
            technical_drivers_csv=business_vars["technical_drivers_csv"],
            constraints_csv=business_vars["constraints_csv"],
            requirements_summary=ctx.requirements_summary,
            existing_systems_csv=business_vars["existing_systems_csv"],
            expected_scale=ctx.expected_scale,
            business_context_block=business_vars["business_context_block"],
            priors_payload_json=priors_payload_json,
            historical_context_section=historical_context_section,
            curated_context_summary_json=curated_context_summary_json,
            today_date=today_date,
        )
    except KeyError as exc:
        raise ValueError(f"Placeholder missing in user_prompt_template: {exc}") from exc

    return system_prompt, user_prompt
