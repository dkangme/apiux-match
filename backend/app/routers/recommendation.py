"""Router for POST /recommendation — orchestrates the full recommendation flow."""

import logging
import json
from typing import List

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.models import (
    RecommendationRequest,
    RecommendationResponse,
    SolicitudPayload,
)
from app.services.cliente_service import get_cliente
from app.services.evaluacion_service import get_evaluacion
from app.services.firestore_service import get_productos
from app.services.matching_engine import calcular_recomendaciones
from app.services.solicitud_service import crear_solicitud

logger = logging.getLogger(__name__)

router = APIRouter(tags=["recommendation"])


def _log_step(step: str, **kwargs) -> None:
    """Emit a structured JSON log entry for an orchestration step."""
    entry = {"step": step, **kwargs}
    logger.info(json.dumps(entry))


@router.post(
    "/recommendation",
    response_model=RecommendationResponse,
    responses={
        404: {"description": "Cliente no encontrado"},
        500: {"description": "Error interno del servidor"},
    },
)
async def post_recommendation(request: RecommendationRequest) -> RecommendationResponse:
    """Orchestrate the recommendation flow for a given client.

    Steps:
    1. Fetch client profile from mock clientes service.
    2. Fetch credit evaluation from mock evaluacion service.
    3. Load product catalog from Firestore (or mock).
    4. Run matching engine to score and rank products.
    5. Build SolicitudPayload from top-2 results and persist via mock solicitudes.
    6. Return RecommendationResponse.

    Raises:
        HTTPException(404): If the client is not found.
        HTTPException(500): For any other unexpected error.
    """
    try:
        # Step 1 — fetch client
        _log_step("get_cliente", rut=request.rut)
        try:
            cliente = await get_cliente(request.rut)
        except HTTPException as http_exc:
            if http_exc.status_code == 404:
                raise HTTPException(status_code=404, detail="Cliente no encontrado")
            raise

        # Step 2 — fetch evaluation
        _log_step("get_evaluacion", rut=request.rut)
        evaluacion = await get_evaluacion(request.rut)

        # Step 3 — load product catalog
        _log_step("get_productos", rut=request.rut)
        productos = get_productos()

        # Step 4 — run matching engine
        _log_step(
            "calcular_recomendaciones",
            rut=request.rut,
            monto=request.monto,
            proposito=request.proposito,
            num_productos=len(productos),
        )
        recomendaciones = calcular_recomendaciones(
            cliente=cliente,
            evaluacion=evaluacion,
            productos=productos,
            monto=request.monto,
            proposito=request.proposito,
        )

        # Enforce maximum of 2 recommendations
        recomendaciones = recomendaciones[:2]

        # Step 5 — create solicitud
        producto_ids: List[str] = [r.producto.id for r in recomendaciones]
        solicitud_payload = SolicitudPayload(
            rut=request.rut,
            monto=request.monto,
            proposito=request.proposito,
            productos_recomendados=producto_ids,
            score=cliente.score,
            nivel_riesgo=evaluacion.nivel_riesgo,
        )
        _log_step(
            "crear_solicitud",
            rut=request.rut,
            productos_recomendados=producto_ids,
        )
        confirmacion = await crear_solicitud(solicitud_payload)

        # Step 6 — build and return response
        num_rec = len(recomendaciones)
        if num_rec == 1:
            mensaje = "Se encontró 1 producto recomendado para tu perfil."
        elif num_rec >= 2:
            mensaje = "Se encontraron 2 productos recomendados para tu perfil."
        else:
            mensaje = "No se encontraron productos recomendados para tu perfil."

        response = RecommendationResponse(
            rut=request.rut,
            nombre_cliente=cliente.nombre,
            solicitud_id=confirmacion.solicitud_id,
            recomendaciones=recomendaciones,
            mensaje=mensaje,
        )

        _log_step(
            "response",
            rut=request.rut,
            solicitud_id=confirmacion.solicitud_id,
            num_recomendaciones=num_rec,
        )
        return response

    except HTTPException:
        # Re-raise HTTP exceptions (404, etc.) without wrapping
        raise
    except Exception as exc:
        logger.error(
            json.dumps(
                {
                    "step": "error",
                    "rut": request.rut,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }
            )
        )
        raise HTTPException(status_code=500, detail="Error interno del servidor")
