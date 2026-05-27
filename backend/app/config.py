from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    MOCK_CLIENTES_URL: str
    MOCK_EVALUACION_URL: str
    MOCK_SOLICITUDES_URL: str
    FIRESTORE_PROJECT_ID: str
    FIRESTORE_ENABLED: bool

    ALLOWED_ORIGINS: str = "http://localhost:3000"
    APP_VERSION: str = "1.0.0"
    SERVICE_NAME: str = "apiux-match-backend"
    HTTP_TIMEOUT: float = 10.0

    @field_validator("MOCK_CLIENTES_URL", "MOCK_EVALUACION_URL", "MOCK_SOLICITUDES_URL")
    @classmethod
    def validate_url_not_empty(cls, v: str, info) -> str:
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} must not be empty")
        return v.rstrip("/")

    @field_validator("FIRESTORE_PROJECT_ID")
    @classmethod
    def validate_project_id_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("FIRESTORE_PROJECT_ID must not be empty")
        return v

    def get_allowed_origins_list(self) -> list[str]:
        """Parse ALLOWED_ORIGINS comma-separated string into a list."""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]


def get_settings() -> Settings:
    """Create and return a validated Settings instance. Crashes on startup if required vars are missing."""
    return Settings()
