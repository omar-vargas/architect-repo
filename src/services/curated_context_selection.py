"""Pure helpers for curated context selection (FASE B).

These functions are intentionally side-effect free (no logging).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def convert_raw_results_to_candidates(
    raw_results: list[dict[str, Any]],
    excluded_process_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Convert raw search results (dicts) into internal candidate dicts."""
    excluded_process_ids = excluded_process_ids or set()
    candidates: list[dict[str, Any]] = []

    for result in raw_results:
        process_id = result.get("process_id", "unknown")
        if process_id in excluded_process_ids:
            continue

        candidate = {
            "process_id": process_id,
            "doc_id": result.get("doc_id", "unknown"),
            "doc_name": result.get("doc_name", "unknown"),
            "doc_type": result.get("doc_type", "unknown"),
            "chunk_index": result.get("chunk_index", 0),
            "chunk_total": result.get("chunk_total", 0),
            "score": result.get("score", 0.0),
            "utility_class": result.get("utility_class", "unknown"),
            "content": result.get("full_content", result.get("content_preview", "")),
        }
        candidates.append(candidate)

    return candidates


def select_balanced_chunks(
    candidates: list[dict[str, Any]],
    *,
    final_top_k: int,
    min_chunk_distance: int,
    doc_type_budget: dict[str, int],
    doc_type_priority: list[str],
    utility_priority: dict[str, int],
    max_chunks_per_doc: int = 2,
) -> list[dict[str, Any]]:
    """Select curated chunks balancing doc_type budget and doc diversity."""

    # Agrupar por doc_type
    by_doc_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        doc_type = candidate["doc_type"]
        by_doc_type[doc_type].append(candidate)

    # Ordenar cada grupo por utility y score
    for doc_type in by_doc_type:
        by_doc_type[doc_type].sort(
            key=lambda x: (
                utility_priority.get(x["utility_class"], 0),
                x["score"],
            ),
            reverse=True,
        )

    # Distribuir presupuesto
    budget: dict[str, int] = dict(doc_type_budget)
    total_budget = sum(budget.values())

    # Ajustar presupuesto si final_top_k es diferente
    if total_budget != final_top_k and total_budget > 0:
        scale = final_top_k / total_budget
        budget = {k: max(1, int(v * scale)) for k, v in budget.items()}

    selected: list[dict[str, Any]] = []
    doc_id_counter: dict[str, int] = defaultdict(int)  # chunks por doc_id
    doc_chunk_indices: dict[str, list[int]] = defaultdict(list)  # índices por doc_id

    # Seleccionar según prioridad de doc_type
    for doc_type in doc_type_priority:
        if doc_type not in by_doc_type:
            continue

        quota = budget.get(doc_type, 0)
        candidates_of_type = by_doc_type[doc_type]

        for candidate in candidates_of_type:
            if len(selected) >= final_top_k:
                break
            if quota <= 0:
                break

            doc_id = candidate["doc_id"]
            chunk_index = candidate["chunk_index"]

            if doc_id_counter[doc_id] >= max_chunks_per_doc:
                continue

            # Validar distancia mínima entre chunks del mismo doc
            if doc_id in doc_chunk_indices:
                too_close = any(
                    abs(chunk_index - existing_idx) < min_chunk_distance
                    for existing_idx in doc_chunk_indices[doc_id]
                )
                if too_close:
                    continue

            rationale = (
                f"doc_type={doc_type} (budget), utility={candidate['utility_class']}, "
                f"score={candidate['score']:.3f}"
            )
            selected.append({**candidate, "rationale": rationale})

            doc_id_counter[doc_id] += 1
            doc_chunk_indices[doc_id].append(chunk_index)
            quota -= 1

        # Reasignar cupo no usado
        if quota > 0:
            unused = quota
            denom_types = [t for t in doc_type_priority if t in budget and t != doc_type]
            if denom_types:
                bonus_each = unused // len(denom_types)
                for other_type in doc_type_priority:
                    if other_type != doc_type and other_type in budget:
                        budget[other_type] += bonus_each
                        break

    # Completar con cualquier candidato disponible si no llegamos a final_top_k
    if len(selected) < final_top_k:
        remaining = final_top_k - len(selected)
        selected_ids = {(c["doc_id"], c["chunk_index"]) for c in selected}

        for candidate in sorted(
            candidates,
            key=lambda x: (
                utility_priority.get(x["utility_class"], 0),
                x["score"],
            ),
            reverse=True,
        ):
            if remaining <= 0:
                break

            doc_id = candidate["doc_id"]
            chunk_index = candidate["chunk_index"]

            if (doc_id, chunk_index) in selected_ids:
                continue
            if doc_id_counter[doc_id] >= max_chunks_per_doc:
                continue

            if doc_id in doc_chunk_indices:
                too_close = any(
                    abs(chunk_index - existing_idx) < min_chunk_distance
                    for existing_idx in doc_chunk_indices[doc_id]
                )
                if too_close:
                    continue

            selected.append({**candidate, "rationale": "filler: high score/utility"})
            doc_id_counter[doc_id] += 1
            doc_chunk_indices[doc_id].append(chunk_index)
            selected_ids.add((doc_id, chunk_index))
            remaining -= 1

    return selected

