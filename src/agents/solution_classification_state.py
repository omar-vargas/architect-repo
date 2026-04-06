"""Actualización de estado tras clasificación de solución."""

from __future__ import annotations

import logging
from typing import Any

from src.agents.solution_classification_workbook import postprocess_workbook_after_llm
from src.domain.enums import ComplexityLevel, ProjectType
from src.domain.state.project_estimation_state import ProjectEstimationState
from src.domain.state.solution_profile import ArchitecturePattern, SolutionProfile, TechnologyStack


def _normalize_enum_value(value: str, prefix: str) -> str:
    value_str = str(value)
    if value_str.startswith(prefix):
        value_str = value_str.replace(prefix, "")
    return value_str.lower()


def apply_solution_classification_to_state(
    state: ProjectEstimationState,
    data: dict[str, Any],
    logger: logging.Logger,
) -> ProjectEstimationState:
    profile_data = data["solution_profile"]

    valid_fields = {
        "project_type",
        "complexity_level",
        "pattern_id",
        "architecture_patterns",
        "technology_stack",
        "solution_summary",
        "key_differentiators",
        "technical_challenges",
        "compliance_requirements",
        "scalability_considerations",
        "gaps",
    }
    extra_fields = set(profile_data.keys()) - valid_fields
    if extra_fields:
        logger.warning("LLM returned extra fields that will be ignored: %s", extra_fields)
        profile_data = {k: v for k, v in profile_data.items() if k in valid_fields}

    project_type_str = _normalize_enum_value(
        profile_data.get("project_type", "web_application"),
        "ProjectType.",
    )
    complexity_str = _normalize_enum_value(
        profile_data.get("complexity_level", "medium"),
        "ComplexityLevel.",
    )

    patterns = [
        ArchitecturePattern(**p) for p in profile_data.get("architecture_patterns", [])
    ]

    recommended_pattern: Any = {}
    if isinstance(state.recommendation_bundle, dict):
        recommended_pattern = state.recommendation_bundle.get("recommended_pattern") or {}
    if not isinstance(recommended_pattern, dict):
        recommended_pattern = {}
    prior_pattern_id = str(recommended_pattern.get("pattern_id") or "").strip()
    llm_pattern_id = str(profile_data.get("pattern_id") or "").strip()
    final_pattern_id = llm_pattern_id or prior_pattern_id or None

    raw_gaps = profile_data.get("gaps", [])
    gaps: list[dict[str, str]] = []
    if isinstance(raw_gaps, list):
        for gap in raw_gaps:
            if not isinstance(gap, dict):
                continue
            gaps.append(
                {
                    "question": str(gap.get("question", "")),
                    "field": str(gap.get("field", "")),
                    "reason": str(gap.get("reason", "")),
                }
            )

    tech_stack_data = profile_data.get("technology_stack", {})
    tech_stack = TechnologyStack(
        frontend=tech_stack_data.get("frontend", []),
        backend=tech_stack_data.get("backend", []),
        database=tech_stack_data.get("database", []),
        infrastructure=tech_stack_data.get("infrastructure", []),
        integration=tech_stack_data.get("integration", []),
        devops=tech_stack_data.get("devops", []),
    )

    state.solution_profile = SolutionProfile(
        project_type=ProjectType(project_type_str),
        complexity_level=ComplexityLevel(complexity_str),
        pattern_id=final_pattern_id,
        architecture_patterns=patterns,
        technology_stack=tech_stack,
        solution_summary=profile_data.get("solution_summary", ""),
        key_differentiators=profile_data.get("key_differentiators", []),
        technical_challenges=profile_data.get("technical_challenges", []),
        compliance_requirements=profile_data.get("compliance_requirements", []),
        scalability_considerations=profile_data.get("scalability_considerations", ""),
        gaps=gaps,
    )
    state.confidence_scores.solution_profile = 0.85

    workbook_json = postprocess_workbook_after_llm(
        data["workbook_json"], state, profile_data, logger
    )
    state.workbook_json = workbook_json
    sheets_count = (
        len(workbook_json.get("sheets", [])) if isinstance(workbook_json, dict) else 0
    )
    logger.info("Workbook JSON saved with %s sheets", sheets_count)
    return state
