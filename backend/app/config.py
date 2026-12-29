"""Central configuration for the SkyWatch backend."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import PositiveInt, SecretStr, Field
from sqlalchemy import URL

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application configuration
    app_name: str = "SkyWatch API"
    app_version: str = "0.1.0"
    app_env: Literal["development", "testing", "production"] = "development"
    debug: bool = False

    # API configuration
    api_prefix: str = "/api/v1"

    # Server configuration
    host: str = "127.0.0.1"
    port: int = 8000

    # CORS configuration
    cors_origins: list[str] = ["http://localhost:5173"]
    
    backend_origin: str = "http://127.0.0.1:8000"

    # Authentication configuration
    session_cookie_name: str = "skywatch_session"
    session_max_age_seconds: PositiveInt = 86400
    session_idle_timeout_seconds: PositiveInt = 3600

    # Database configuration
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_db: str = "skywatch"
    postgres_user: str = "skywatch"
    postgres_password: SecretStr

    # External API configuration
    spacecatalog_base_url: str = "https://spacecatalog.org/api/v1"

    # Scheduler configuration
    scheduler_enabled: bool = True
    events_sync_interval_hours: PositiveInt = 24
    news_sync_interval_hours: PositiveInt = 24

    # Observation Conditions gRPC configuration
    observation_grpc_address: str = "127.0.0.1:50051"
    observation_grpc_timeout_seconds: PositiveInt = 30

    # Location Finder configuration
    location_finder_base_url: str = "http://127.0.0.1:8003"
    location_finder_timeout_seconds: float = Field(default=180.0, gt=0)
    location_finder_geocoding_timeout_seconds: float = Field(default=20.0, gt=0)

    # Astro Destination configuration
    astro_destination_base_url: str = "http://127.0.0.1:8004"
    astro_destination_timeout_seconds: float = Field(default=15.0, gt=0)

    # LLM service configuration
    llm_base_url: str = "http://127.0.0.1:8005"
    llm_timeout_seconds: float = 75.0

    location_finder_destination_timeout_seconds: float = Field(
        default=75.0,
        gt=0,
    )

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @property
    def database_url(self) -> URL:
        """Construct the PostgreSQL connection URL."""
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
    @property
    def session_cookie_secure(self) -> bool:
        """Require HTTPS for session cookies in production."""
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached instance of application settings."""
    return Settings()
