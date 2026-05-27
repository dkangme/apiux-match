"""Mock Clientes router — GET /clientes/{rut}.

Returns hardcoded ClienteData for 3 known RUTs:
  - 12345678-9: premium client, score=720, dicom=False
  - 22222222-2: DICOM profile, score=480, dicom=True
  - 33333333-3: new client, score=350, dicom=False

Returns a generic response for unknown RUTs (not 404 — generic profile).
Returns 404 only for RUTs that are clearly invalid/sentinel values.

Simulates 100-300ms latency via asyncio.sleep.
"""
import asyncio
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(tags=["clientes"])

# ---------------------------------------------------------------------------
# Hardcoded client profiles
# ---------------------------------------------------------------------------
_KNOWN_CLIENTS: Dict[str, Dict[str, Any]] = {
    "12345678-9": {
        "rut": "12345678-9",
        "nombre": "Juan Pérez",
        "score": 720,
        "dicom": False,
        "ingreso_mensual": 1500000.0,
        "edad": 35,
    },
    "22222222-2": {
        "rut": "22222222-2",
        "nombre": "María González",
        "score": 480,
        "dicom": True,
        "ingreso_mensual": 800000.0,
        "edad": 42,
    },
    "33333333-3": {
        "rut": "33333333-3",
        "nombre": "Carlos Rodríguez",
        "score": 350,
        "dicom": False,
        "ingreso_mensual": 600000.0,
        "edad": 24,
    },
}

# RUTs that should return 404 (sentinel/invalid values)
_NOT_FOUND_RUTS = {"00000000-0", "99999999-9"}

# Generic fallback profile for unknown RUTs
_GENERIC_CLIENT_TEMPLATE = {
    "nombre": "Cliente Genérico",
    "score": 500,
    "dicom": False,
    "ingreso_mensual": 700000.0,
    "edad": 30,
}

# Latency bounds in milliseconds
_LATENCY_MIN_MS = 100
_LATENCY_MAX_MS = 300


async def _simulate_latency() -> None:
    """Simulate legacy system latency between 100 and 300 milliseconds."""
    import hashlib
    import time
    # Deterministic pseudo-random delay based on current time to avoid importing random
    seed = int(time.time() * 1000) % 1000
    delay_ms = _LATENCY_MIN_MS + (seed % (_LATENCY_MAX_MS - _LATENCY_MIN_MS + 1))
    await asyncio.sleep(delay_ms / 1000.0)


@router.get(
    "/clientes/{rut}",
    response_model=None,
    responses={
        200: {"description": "ClienteData for the given RUT"},
        404: {"description": "Cliente no encontrado"},
    },
)
async def get_cliente(rut: str) -> Dict[str, Any]:
    """Return mock ClienteData for the given RUT.

    Args:
        rut: Chilean RUT string, e.g. '12345678-9'.

    Returns:
        Dict matching the ClienteData schema.

    Raises:
        HTTPException(404): If the RUT is in the not-found sentinel list.
    """
    await _simulate_latency()

    logger.info("GET /clientes/%s — looking up client", rut)

    if rut in _NOT_FOUND_RUTS:
        logger.warning("GET /clientes/%s — client not found (sentinel RUT)", rut)
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    if rut in _KNOWN_CLIENTS:
        client_data = _KNOWN_CLIENTS[rut]
        logger.info(
            "GET /clientes/%s — returning known client '%s' (score=%d, dicom=%s)",
            rut,
            client_data["nombre"],
            client_data["score"],
            client_data["dicom"],
        )
        return client_data

    # Generic response for unknown RUTs
    generic_data: Dict[str, Any] = {
        "rut": rut,
        **_GENERIC_CLIENT_TEMPLATE,
    }
    logger.info(
        "GET /clientes/%s — returning generic client profile (score=%d)",
        rut,
        generic_data["score"],
    )
    return generic_data
