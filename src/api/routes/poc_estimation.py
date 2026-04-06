"""PoC Estimation endpoint - exposes estimation flow via HTTP."""

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status
from starlette.datastructures import UploadFile as StarletteUploadFile

from src.api.models import EstimateRequest, EstimateResponse
from src.orchestration.graph_builder import build_estimation_graph
from src.orchestration.graph_state import GraphState
from src.services.estimation_flow import build_estimate_response
from src.services.text_extraction import consolidate_raw_text, extract_text_from_upload


logger = logging.getLogger(__name__)

# Router
router = APIRouter(prefix="/poc", tags=["PoC Estimation"])


async def _parse_estimate_request(request: Request) -> EstimateRequest:
    """
    JSON body (application/json) o multipart/form-data con:
    - payload: string JSON con los mismos campos que EstimateRequest
    - files: cero o más archivos (pdf, docx, txt, xlsx); su texto se fusiona con raw_text.
    """
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type.lower():
        form = await request.form()
        payload_field = form.get("payload")
        if not isinstance(payload_field, str):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="En multipart se requiere el campo 'payload' con el JSON del cuerpo (string).",
            )
        try:
            body: dict[str, Any] = json.loads(payload_field)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"JSON inválido en payload: {exc}",
            ) from exc

        rt = body.get("raw_text")
        raw_manual = (rt.strip() if isinstance(rt, str) else "") or ""

        file_parts: list[tuple[str, str]] = []
        for item in form.getlist("files"):
            if not isinstance(item, StarletteUploadFile):
                continue
            if not item.filename:
                continue
            try:
                name, text = await extract_text_from_upload(item)
            except ValueError as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=str(exc),
                ) from exc
            if text.strip():
                file_parts.append((name, text))

        if file_parts:
            body["raw_text"] = consolidate_raw_text(raw_manual, file_parts)

        return EstimateRequest.model_validate(body)

    try:
        body_json = await request.json()
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Cuerpo JSON inválido: {exc}",
        ) from exc
    return EstimateRequest.model_validate(body_json)


@router.post(
    "/estimate",
    response_model=EstimateResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute PoC estimation flow with LangGraph",
    description=(
        "Executes multi-agent estimation flow using LangGraph:\n"
        "0. FASE 0 (optional): Structure raw text from preventa\n"
        "1. FASE A: Build project context (process_context agent)\n"
        "2. FASE B: Classify solution with SQL historical context\n"
        "3. FASE C: Pattern recommendation (dual retrieval)\n"
        "4. Generate complete workbook structure\n\n"
        "Input can be either:\n"
        "- **raw_text**: Unstructured text (triggers Fase 0)\n"
        "- **Structured fields**: project_name, client_name, etc. (skips Fase 0)\n\n"
        "Also supports **multipart/form-data**: form field `payload` (JSON string) plus optional "
        "`files` (pdf, docx, txt, xlsx); file contents are merged into `raw_text` for Fase 0.\n\n"
        "Returns normalized solution profile with confidence scores."
    ),
    responses={
        200: {
            "description": "Successful estimation",
            "model": EstimateResponse,
        },
        422: {
            "description": "Validation error - missing required fields",
            "content": {
                "application/json": {
                    "example": {
                        "detail": [
                            {
                                "loc": ["body", "estimation_id"],
                                "msg": "field required",
                                "type": "value_error.missing",
                            }
                        ]
                    }
                }
            },
        },
        500: {
            "description": "Internal server error - agent execution failed",
            "content": {
                "application/json": {
                    "example": {
                        "detail": "Agent execution failed: Could not parse JSON from LLM response"
                    }
                }
            },
        },
    },
)
async def estimate(request: Request) -> EstimateResponse:
    """
    Execute PoC estimation flow using LangGraph.

    Accepts ``application/json`` or ``multipart/form-data`` (see module docstring).
    """
    request_model = await _parse_estimate_request(request)
    logger.info("Received estimation request: %s", request_model.estimation_id)

    # Validar input
    is_valid, error_msg = request_model.validate_input()
    if not is_valid:
        logger.error("Invalid request: %s", error_msg)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=error_msg,
        )

    try:
        # Obtener container y construir graph
        from src.config.container import get_container

        container = get_container()

        logger.info("Building LangGraph workflow...")
        graph = build_estimation_graph(container)

        # Preparar exclude_process_ids
        exclude_process_ids = []
        if request_model.exclude_process_id:
            exclude_process_ids.append(request_model.exclude_process_id)
        if request_model.exclude_process_ids:
            exclude_process_ids.extend(request_model.exclude_process_ids)
        # Deduplicate while preserving order
        exclude_process_ids = list(dict.fromkeys([x for x in exclude_process_ids if x]))

        # Preparar query para búsqueda
        project_query = (
            request_model.requirements_summary
            or request_model.project_name
            or (
                request_model.general_info.project_objective
                if request_model.general_info
                else ""
            )
            or "Proyecto a estimar"
        )

        # Crear estado inicial para LangGraph
        initial_state: GraphState = {
            "estimation_id": request_model.estimation_id,
            "project_query": project_query,
            "raw_process_input": request_model.model_dump(),
            "exclude_process_ids": exclude_process_ids,
            "current_phase": "pending",
            "retry_count": 0,
            "error_message": None,
            "validation_passed": True,
        }

        # Ejecutar workflow de LangGraph
        logger.info("Executing LangGraph workflow for: %s", request_model.estimation_id)
        final_state = await graph.ainvoke(initial_state)

        # Extraer estimation_state del resultado
        estimation_state = final_state["estimation_state"]

        if not estimation_state.solution_profile:
            raise ValueError("LangGraph workflow did not produce solution_profile")

        response = build_estimate_response(
            estimation_state, estimation_id=request_model.estimation_id
        )

        logger.info("Estimation completed successfully: %s", request_model.estimation_id)

        return response

    except ValueError as e:
        # Error de validación o parseo
        logger.error("Validation error in estimation: %s", e)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )

    except Exception as e:
        # Error interno: detalle solo en logs, no en la respuesta (evita filtrar stack/internals).
        logger.error("Internal error in estimation: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent execution failed",
        )


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check if the PoC estimation endpoint is healthy",
)
async def health() -> dict[str, Any]:
    """
    Health check endpoint.

    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": "poc-estimation",
        "version": "1.0.0",
    }
