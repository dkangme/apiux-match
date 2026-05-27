"""Standalone script to seed the Apiux Match product catalog into Cloud Firestore.

Usage:
    FIRESTORE_PROJECT_ID=my-project python seed_firestore.py

The script is idempotent: it upserts each product by its 'id' field so repeated
runs do not create duplicates.

Environment variables:
    FIRESTORE_PROJECT_ID  (required) GCP project that hosts the Firestore database.
    FIRESTORE_ENABLED     (optional) Set to 'true' to use real Firestore; defaults to
                          'true' when running this script directly.
"""

import os
import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("seed_firestore")

# ---------------------------------------------------------------------------
# Product catalog — 4 realistic products covering all tipos
# ---------------------------------------------------------------------------
PRODUCTS = [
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
            "Ideal para gastos personales, viajes o imprevistos. "
            "Sin restricci\u00f3n DICOM para montos menores."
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
            "Tasa fija preferencial, plazos de hasta 30 a\u00f1os. "
            "Requiere historial crediticio limpio."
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
            "Aprobaci\u00f3n r\u00e1pida en 24 horas. "
            "Cubre hasta el 80% del valor del veh\u00edculo."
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
            "Per\u00edodo de gracia durante la carrera. "
            "Tasa preferencial para j\u00f3venes menores de 30 a\u00f1os."
        ),
    },
]


def _get_project_id() -> str:
    """Read FIRESTORE_PROJECT_ID from environment, raising if absent or empty."""
    project_id = os.environ.get("FIRESTORE_PROJECT_ID", "").strip()
    if not project_id:
        raise ValueError(
            "Environment variable FIRESTORE_PROJECT_ID is required but not set or empty. "
            "Export it before running this script: "
            "export FIRESTORE_PROJECT_ID=your-gcp-project-id"
        )
    return project_id


def seed(project_id: str | None = None) -> int:
    """Upsert the 4 products into the Firestore 'productos' collection.

    Args:
        project_id: GCP project ID. If None, reads from FIRESTORE_PROJECT_ID env var.

    Returns:
        Number of products upserted.

    Raises:
        ValueError: If FIRESTORE_PROJECT_ID is not set.
        Exception: If the Firestore connection or write fails.
    """
    if project_id is None:
        project_id = _get_project_id()

    logger.info("Connecting to Firestore project '%s'", project_id)

    try:
        from google.cloud import firestore as _firestore  # type: ignore
        db = _firestore.Client(project=project_id)
    except Exception as exc:
        logger.error("Failed to create Firestore client: %s", exc)
        raise

    collection_ref = db.collection("productos")
    upserted = 0

    for product in PRODUCTS:
        doc_id = product["id"]
        try:
            doc_ref = collection_ref.document(doc_id)
            doc_ref.set(product)  # set() is idempotent — overwrites if exists
            logger.info("Upserted product '%s' (%s)", doc_id, product["nombre"])
            upserted += 1
        except Exception as exc:
            logger.error("Failed to upsert product '%s': %s", doc_id, exc)
            raise

    logger.info("Seeding complete: %d products upserted into 'productos' collection", upserted)
    return upserted


if __name__ == "__main__":
    try:
        count = seed()
        print(f"Successfully seeded {count} products into Firestore.")
        sys.exit(0)
    except Exception as exc:
        logger.error("Seeding failed: %s", exc)
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
