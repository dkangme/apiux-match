"""One-time script to seed the Firestore 'productos' collection with the product catalog.

Usage:
    FIRESTORE_PROJECT_ID=my-project python -m app.seed_firestore

The script is idempotent: it uses the product id as the Firestore document id,
so running it multiple times will overwrite existing documents with the same data.
"""
import logging
import sys

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)


def seed() -> None:
    """Seed the Firestore 'productos' collection."""
    import os

    project_id = os.environ.get("FIRESTORE_PROJECT_ID")
    if not project_id:
        logger.error("FIRESTORE_PROJECT_ID environment variable is required")
        sys.exit(1)

    try:
        from google.cloud import firestore  # type: ignore
    except ImportError as exc:
        logger.error("google-cloud-firestore is not installed: %s", exc)
        sys.exit(1)

    from app.services.firestore_service import _MOCK_PRODUCTS as MOCK_PRODUCTOS

    client = firestore.Client(project=project_id)
    collection_ref = client.collection("productos")

    for producto in MOCK_PRODUCTOS:
        doc_data = producto.model_dump()
        doc_ref = collection_ref.document(producto.id)
        doc_ref.set(doc_data)
        logger.info("Seeded product: %s (%s)", producto.id, producto.nombre)

    logger.info("Seeding complete \u2014 %d products written to Firestore project '%s'", len(MOCK_PRODUCTOS), project_id)


if __name__ == "__main__":
    seed()
