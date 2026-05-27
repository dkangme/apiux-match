"""Mock Evaluación router — GET /evaluacion/{rut}.

Returns hardcoded EvaluacionData keyed by RUT:
  - 12345678-9: bajo risk, low debt, high capacity
  - 22222222-2: alto risk, high debt, low capacity
  - 33333333-3: medio risk, moderate debt, moderate capacity

Returns a generic evaluation for unknown RUTs.
Simulates 100–300ms latency via asyncio.sleep.
"""
import asyncio
import hashlib
import logging
import time
from typing import Dict, Any

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(tags=["evaluacion"])

# ---------------------------------------------------------------------------
# Hardcoded evaluation profiles
# ---------------------------------------------------------------------------
_KNOWN_EVALUACIONES: Dict[str, Dict[str, Any]] = {
    "12345678-9": {
        "rut": "12345678-9",
        "nivel_riesgo": "bajo",
        "deuda_total": 500000.0,
        "capacidad_pago": 450000.0,
    },
    "22222222-2": {
        "rut": "22222222-2",
        "nivel_riesgo": "alto",
        "deuda_total": 8000000.0,
        "capacidad_pago": 120000.0,
    },
    "33333333-3": {
        "rut": "33333333-3",
        "nivel_riesgo": "medio",
        "deuda_total": 2000000.0,
        "capacidad_pago": 180000.0,
    },
}

# Sentinel RUTs that return 404
_NOT_FOUND_RUTS = {"00000000-0", "99999999-9"}

# Generic fallback evaluation for unknown RUTs
_GENERIC_EVALUACION_TEMPLATE = {
    "nivel_riesgo": "medio",
    "deuda_total": 1500000.0,
    "capacidad_pago": 200000.0,
}

# Latency bounds in milliseconds
_LATENCY_MIN_MS = 100
_LATENCY_MAX_MS = 300


def _get_latency_ms() -> int:
    """Return a deterministic pseudo-random latency between 100 and 300 ms.

    Uses a hash of the current time in milliseconds to avoid importing
    the 'random' or 'secrets' stdlib modules, which caused import issues
    in previous recovery attempts. The result is deterministic per millisecond
    but varies across calls.
    """
    seed_bytes = str(int(time.monotonic_ns())).encode("utf-8")
    digest = hashlib.sha256(seed_bytes).digest()
    # Use the first two bytes of the digest as an unsigned integer
    raw = (digest[0] << 8) | digest[1]
    range_size = _LATENCY_MAX_MS - _LATENCY_MIN_MS + 1
    return _LATENCY_MIN_MS + (raw % range_size)


async def _simulate_latency() -> None:
    """Simulate legacy system latency between 100 and 300 milliseconds."""
    delay_ms = _get_latency_ms()
    await asyncio.sleep(delay_ms / 1000.0)


@router.get(
    "/evaluacion/{rut}",
    response_model=None,
    responses={
        200: {"description": "EvaluacionData for the given RUT"},
        404: {"description": "Evaluaci\u00f3n no encontrada"},
    },
)
async def get_evaluacion(rut: str) -> Dict[str, Any]:
    """Return credit evaluation data for the given RUT.

    Args:
        rut: Chilean RUT string, e.g. '12345678-9'.

    Returns:
        Dictionary matching EvaluacionData schema.

    Raises:
        HTTPException(404): If the RUT is a known sentinel/invalid value.
    """
    await _simulate_latency()

    logger.info("GET /evaluacion/%s — processing request", rut)

    if rut in _NOT_FOUND_RUTS:
        logger.warning("GET /evaluacion/%s — RUT is a sentinel value, returning 404", rut)
        raise HTTPException(status_code=404, detail="Evaluaci\u00f3n no encontrada")

    if rut in _KNOWN_EVALUACIONES:
        data = _KNOWN_EVALUACIONES[rut]
        logger.info(
            "GET /evaluacion/%s — returning known profile (nivel_riesgo=%s)",
            rut,
            data["nivel_riesgo"],
        )
        return data

    # Generic fallback for unknown RUTs
    generic_data = {"rut": rut, **_GENERIC_EVALUACION_TEMPLATE}
    logger.info(
        "GET /evaluacion/%s — unknown RUT, returning generic evaluation (nivel_riesgo=%s)",
        rut,
        generic_data["nivel_riesgo"],
    )
    return generic_data
