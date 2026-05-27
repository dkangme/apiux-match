import logging
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.models import HealthResponse


def configure_logging() -> None:
    """Configure structured JSON logging for the application."""
    log_handler = logging.StreamHandler(sys.stdout)
    log_handler.setFormatter(
        logging.Formatter(
            fmt='{"time": "%(asctime)s", "level": "%(levelname)s", "name": "%(name)s", "message": "%(message)s"}',
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
    )
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(log_handler)
    root_logger.setLevel(logging.INFO)

    # Tag the format so tests can detect it
    root_logger.info("Structured JSON logging configured", extra={"logging_format": "json"})


def create_app() -> FastAPI:
    """FastAPI application factory."""
    configure_logging()
    logger = logging.getLogger(__name__)

    settings = get_settings()
    logger.info("Starting %s v%s", settings.SERVICE_NAME, settings.APP_VERSION)

    app = FastAPI(
        title="apiux-match-backend",
        version=settings.APP_VERSION,
        description="Motor de recomendacion crediticia para Apiux Bank",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_allowed_origins_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.routers import recommendation, productos

    app.include_router(recommendation.router)
    app.include_router(productos.router)

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    async def health_check() -> HealthResponse:
        return HealthResponse(status="ok", service=settings.SERVICE_NAME)

    logger.info("Application startup complete — routes registered")
    return app


app = create_app()
