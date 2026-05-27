"""Mock Services FastAPI application — simulates all three legacy systems.

Exposes:
  GET  /health          — health check
  GET  /clientes/{rut}  — mock cliente data
  GET  /evaluacion/{rut} — mock evaluacion data
  POST /solicitudes     — mock solicitud creation
"""
import logging
import sys

from fastapi import FastAPI

from app.clientes import router as clientes_router
from app.evaluacion import router as evaluacion_router
from app.solicitudes import router as solicitudes_router


def configure_logging() -> None:
    """Configure structured JSON logging."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            fmt='{"time": "%(asctime)s", "level": "%(levelname)s", "name": "%(name)s", "message": "%(message)s"}',
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="apiux-match-mocks",
    version="1.0.0",
    description="Mock legacy system simulators for Apiux Match",
)

app.include_router(clientes_router)
app.include_router(evaluacion_router)
app.include_router(solicitudes_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """Return health status for the mock services."""
    logger.info("GET /health — mock services healthy")
    return {"status": "ok", "service": "apiux-match-mocks", "version": "1.0.0"}


logger.info("Mock services application started — routes registered")
