"""Solicitud service — submits a loan application to the mock solicitudes service."""

import logging

import httpx
from fastapi import HTTPException

from app.config import get_settings
from app.models import SolicitudConfirmacion, SolicitudPayload

logger = logging.getLogger(__name__)


async def crear_solicitud(payload: SolicitudPayload) -> SolicitudConfirmacion:
    """Submit a loan application to the mock solicitudes service.

    Args:
        payload: SolicitudPayload containing RUT, amount, purpose, recommended
                 product IDs, score, and risk level.

    Returns:
        SolicitudConfirmacion with solicitud_id, estado, and timestamp.

    Raises:
        HTTPException(500): If the mock service returns an unexpected status.
        Exception: If the HTTP request fails at the network level or the response
                   cannot be parsed as valid JSON / SolicitudConfirmacion.
    """
    settings = get_settings()
    url = f"{settings.MOCK_SOLICITUDES_URL}/solicitudes"
    logger.info(
        "Creating solicitud for RUT '%s', monto=%.0f, proposito='%s'",
        payload.rut,
        payload.monto,
        payload.proposito,
    )

    try:
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            response = await client.post(url, json=payload.model_dump())
    except httpx.RequestError as exc:
        logger.error("Network error while calling mock solicitudes service: %s", exc)
        raise

    if response.status_code not in (200, 201):
        logger.error(
            "Unexpected status %d from mock solicitudes service for RUT '%s'",
            response.status_code,
            payload.rut,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Mock solicitudes service returned unexpected status {response.status_code}",
        )

    try:
        data = response.json()
    except Exception as exc:
        logger.error("Failed to parse JSON response from mock solicitudes service: %s", exc)
        raise

    try:
        confirmacion = SolicitudConfirmacion(**data)
    except Exception as exc:
        logger.error("Failed to map response to SolicitudConfirmacion for RUT '%s': %s", payload.rut, exc)
        raise

    logger.info(
        "Solicitud created: id='%s', estado='%s'",
        confirmacion.solicitud_id,
        confirmacion.estado,
    )
    return confirmacion
