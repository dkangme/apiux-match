"""Firestore service — reads the product catalog from Cloud Firestore.

When FIRESTORE_ENABLED is False (or Firestore is unavailable), the service
falls back to an in-memory mock catalog of 4 realistic products so that the
rest of the application can run without a live GCP project.
"""

import logging
from typing import List

from app.config import get_settings
from app.models import Producto

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-memory fallback catalog (used when FIRESTORE_ENABLED=false)
# ---------------------------------------------------------------------------
_MOCK_PRODUCTS: List[dict] = [
    {
        "id": "prod_001",
        "nombre": "Cr\u00e9dito Consumo Flex",
        "tipo": "credito_consumo",
        "tasa_interes": 0.18,
        "monto_minimo": 500000.0,
        "monto_maximo": 15000000.0,
        "plazo_minimo_meses": 12,
        "plazo_maximo_meses": 60,
        "requiere_sin_dicom": False,
        "score_minimo": 500,
        "descripcion": (
            "Cr\u00e9dito de consumo flexible con tasas competitivas. "
            "Ideal para gastos personales, viajes o imprevistos."
        ),
    },
    {
        "id": "prod_002",
        "nombre": "Cr\u00e9dito Hipotecario Plus",
        "tipo": "credito_hipotecario",
        "tasa_interes": 0.045,
        "monto_minimo": 20000000.0,
        "monto_maximo": 500000000.0,
        "plazo_minimo_meses": 120,
        "plazo_maximo_meses": 360,
        "requiere_sin_dicom": True,
        "score_minimo": 650,
        "descripcion": (
            "Cr\u00e9dito hipotecario para adquisici\u00f3n de vivienda. "
            "Tasa fija preferencial, plazos de hasta 30 a\u00f1os."
        ),
    },
    {
        "id": "prod_003",
        "nombre": "Cr\u00e9dito Auto Express",
        "tipo": "credito_auto",
        "tasa_interes": 0.09,
        "monto_minimo": 3000000.0,
        "monto_maximo": 30000000.0,
        "plazo_minimo_meses": 24,
        "plazo_maximo_meses": 72,
        "requiere_sin_dicom": True,
        "score_minimo": 580,
        "descripcion": (
            "Financiamiento para veh\u00edculos nuevos y usados. "
            "Aprobaci\u00f3n r\u00e1pida en 24 horas."
        ),
    },
    {
        "id": "prod_004",
        "nombre": "Cr\u00e9dito Educaci\u00f3n Superior",
        "tipo": "credito_educacion",
        "tasa_interes": 0.06,
        "monto_minimo": 1000000.0,
        "monto_maximo": 20000000.0,
        "plazo_minimo_meses": 12,
        "plazo_maximo_meses": 120,
        "requiere_sin_dicom": False,
        "score_minimo": 450,
        "descripcion": (
            "Cr\u00e9dito para estudios universitarios y postgrados. "
            "Per\u00edodo de gracia durante la carrera."
        ),
    },
]


def _load_mock_products() -> List[Producto]:
    """Return the in-memory mock product catalog."""
    logger.info("FIRESTORE_ENABLED=false — using in-memory mock product catalog (%d products)", len(_MOCK_PRODUCTS))
    return [Producto(**p) for p in _MOCK_PRODUCTS]


def _load_firestore_products(project_id: str) -> List[Producto]:
    """Fetch all documents from the Firestore 'productos' collection.

    Args:
        project_id: GCP project ID.

    Returns:
        List of Producto objects.

    Raises:
        Exception: If the Firestore client cannot be created or the query fails.
    """
    try:
        from google.cloud import firestore as _firestore  # type: ignore
        db = _firestore.Client(project=project_id)
    except Exception as exc:
        logger.error("Failed to create Firestore client for project '%s': %s", project_id, exc)
        raise

    try:
        docs = db.collection("productos").stream()
        products: List[Producto] = []
        for doc in docs:
            data = doc.to_dict()
            if data:
                try:
                    products.append(Producto(**data))
                except Exception as parse_exc:
                    logger.warning("Skipping malformed product document '%s': %s", doc.id, parse_exc)
        logger.info("Loaded %d products from Firestore project '%s'", len(products), project_id)
        return products
    except Exception as exc:
        logger.error("Failed to query Firestore 'productos' collection: %s", exc)
        raise


def get_productos() -> List[Producto]:
    """Return the full product catalog.

    Reads from Cloud Firestore when FIRESTORE_ENABLED=true; otherwise returns
    the in-memory mock catalog.

    Returns:
        List of Producto objects.

    Raises:
        Exception: If Firestore is enabled but the connection or query fails.
    """
    settings = get_settings()

    if not settings.FIRESTORE_ENABLED:
        return _load_mock_products()

    logger.info("FIRESTORE_ENABLED=true — fetching products from Firestore")
    return _load_firestore_products(settings.FIRESTORE_PROJECT_ID)
