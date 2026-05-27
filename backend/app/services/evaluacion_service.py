import logging

import httpx
from fastapi import HTTPException

from app.config import get_settings
from app.models import EvaluacionData

logger = logging.getLogger(__name__)


async def get_evaluacion(rut: str) -> EvaluacionData:
    """Fetch credit evaluation data from the mock evaluacion service.

    Args:
        rut: Chilean RUT string, e.g. '12345678-9'.

    Returns:
        EvaluacionData populated from the mock service response.

    Raises:
        HTTPException(404): If the mock service returns HTTP 404.
        HTTPException(500): If the mock service returns an unexpected error status.
        Exception: If the HTTP request fails at the network level or the response
                   cannot be parsed as valid JSON / EvaluacionData.
    """
    settings = get_settings()
    url = f"{settings.MOCK_EVALUACION_URL}/evaluacion/{rut}"
    logger.info("Fetching evaluation data for RUT '%s' from %s", rut, url)

    try:
        async with httpx.AsyncClient(timeout=settings.HTTP_TIMEOUT) as client:
            response = await client.get(url)
    except httpx.RequestError as exc:
        logger.error("Network error while calling mock evaluacion service: %s", exc)
        raise

    if response.status_code == 404:
        logger.warning("Evaluation not found for RUT '%s' (HTTP 404)", rut)
        raise HTTPException(status_code=404, detail="Evaluaci\u00f3n no encontrada")

    if response.status_code != 200:
        logger.error(
            "Unexpected status %d from mock evaluacion service for RUT '%s'",
            response.status_code,
            rut,
        )
        raise HTTPException(
            status_code=500,
            detail=f"Mock evaluacion service returned unexpected status {response.status_code}",
        )

    try:
        data = response.json()
    except Exception as exc:
        logger.error("Failed to parse JSON response from mock evaluacion service: %s", exc)
        raise

    try:
        evaluacion = EvaluacionData(**data)
    except Exception as exc:
        logger.error("Failed to map response to EvaluacionData for RUT '%s': %s", rut, exc)
        raise

    logger.info(
        "Successfully fetched evaluation for RUT '%s' (nivel_riesgo=%s, capacidad_pago=%.0f)",
        rut,
        evaluacion.nivel_riesgo,
        evaluacion.capacidad_pago,
    )
    return evaluacion
