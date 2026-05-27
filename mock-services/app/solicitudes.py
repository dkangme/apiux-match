"""Mock Solicitudes router — POST /solicitudes.

Accepts a SolicitudPayload and returns a SolicitudConfirmacion with:
  - A generated solicitud_id in the format SOL-YYYYMMDD-<uuid4().hex[:6]>
  - estado: 'creada'
  - timestamp: ISO 8601 UTC

Simulates 100-300ms latency via asyncio.sleep.
"""
import asyncio
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(tags=["solicitudes"])

# Latency bounds in milliseconds
_LATENCY_MIN_MS = 100
_LATENCY_MAX_MS = 300


# ---------------------------------------------------------------------------
# Local Pydantic models (mirror of backend models — no cross-import)
# ---------------------------------------------------------------------------

class SolicitudPayload(BaseModel):
    """Payload for creating a new solicitud."""

    rut: str = Field(..., description="Chilean RUT e.g. '12345678-9'")
    monto: float = Field(..., description="Requested amount in CLP")
    proposito: str = Field(..., description="Purpose: consumo, vivienda, auto, educacion")
    productos_recomendados: List[str] = Field(..., description="List of producto ids")
    score: int = Field(..., description="Client credit score")
    nivel_riesgo: str = Field(..., description="Risk level: bajo, medio, alto")


class SolicitudConfirmacion(BaseModel):
    """Confirmation returned after creating a solicitud."""

    solicitud_id: str = Field(..., description="Generated solicitud identifier")
    estado: str = Field(..., description="creada or pendiente")
    timestamp: str = Field(..., description="ISO 8601 UTC timestamp")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _simulate_latency() -> None:
    """Simulate legacy system latency between 100 and 300 milliseconds."""
    seed = int(time.time() * 1000) % 1000
    delay_ms = _LATENCY_MIN_MS + (seed % (_LATENCY_MAX_MS - _LATENCY_MIN_MS + 1))
    await asyncio.sleep(delay_ms / 1000.0)


def _generate_solicitud_id() -> str:
    """Generate a unique solicitud ID in the format SOL-YYYYMMDD-<hex6>."""
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    hex_suffix = uuid.uuid4().hex[:6]
    return f"SOL-{date_str}-{hex_suffix}"


def _current_iso_timestamp() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post(
    "/solicitudes",
    response_model=SolicitudConfirmacion,
    status_code=201,
    responses={
        201: {"description": "Solicitud created successfully"},
        422: {"description": "Validation error"},
    },
)
async def create_solicitud(payload: SolicitudPayload) -> SolicitudConfirmacion:
    """Create a new solicitud and return a confirmation.

    Args:
        payload: SolicitudPayload with RUT, monto, proposito, productos, score, nivel_riesgo.

    Returns:
        SolicitudConfirmacion with generated solicitud_id, estado='creada', and ISO timestamp.
    """
    await _simulate_latency()

    solicitud_id = _generate_solicitud_id()
    timestamp = _current_iso_timestamp()

    logger.info(
        "POST /solicitudes — created solicitud_id=%s for RUT=%s monto=%.0f proposito=%s",
        solicitud_id,
        payload.rut,
        payload.monto,
        payload.proposito,
    )

    return SolicitudConfirmacion(
        solicitud_id=solicitud_id,
        estado="creada",
        timestamp=timestamp,
    )
