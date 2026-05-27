"""Router for GET /productos — returns the full product catalog."""

import logging

from fastapi import APIRouter, HTTPException
from typing import List

from app.models import Producto
from app.services.firestore_service import get_productos

logger = logging.getLogger(__name__)

router = APIRouter(tags=["productos"])


@router.get(
    "/productos",
    response_model=List[Producto],
    responses={
        500: {"description": "Error interno del servidor"},
    },
)
async def list_productos() -> List[Producto]:
    """Return the full product catalog from Firestore (or in-memory mock).

    Returns:
        List of Producto objects.

    Raises:
        HTTPException(500): If the product catalog cannot be loaded.
    """
    try:
        productos = get_productos()
        logger.info("GET /productos — returning %d products", len(productos))
        return productos
    except Exception as exc:
        logger.error(
            "GET /productos — failed to load products: %s: %s",
            type(exc).__name__,
            exc,
        )
        raise HTTPException(status_code=500, detail="Error interno del servidor")
