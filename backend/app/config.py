"""Application configuration classes loaded from environment variables."""

import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"

# Load environment variables from backend/.env if present.
load_dotenv(BASE_DIR / ".env")


def _default_sqlite_uri() -> str:
    """Build the default SQLite URI pointing to backend/instance/skillswap.db."""
    db_path = (INSTANCE_DIR / "skillswap.db").as_posix()
    return f"sqlite:///{db_path}"


def _token_expiry() -> timedelta:
    """Parse access token expiration duration in minutes from environment."""
    raw_minutes = os.getenv("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", "60")
    try:
        minutes = int(raw_minutes)
        if minutes <= 0:
            raise ValueError
    except ValueError:
        minutes = 60
    return timedelta(minutes=minutes)


def _parse_cors_origins(default: list[str]) -> list[str]:
    """Parse comma-separated CORS origins from environment configuration."""
    raw = os.getenv("CORS_ORIGINS", "")
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or default


class BaseConfig:
    """Shared default settings across all environments."""

    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = _token_expiry()
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_HEADER_NAME = "Authorization"
    JWT_HEADER_TYPE = "Bearer"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False


class DevelopmentConfig(BaseConfig):
    """Local development settings using SQLite."""

    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or _default_sqlite_uri()
    CORS_ORIGINS = _parse_cors_origins(["http://localhost:8000", "http://127.0.0.1:8000"])


class TestingConfig(BaseConfig):
    """Isolated test suite settings using in-memory SQLite and ephemeral secrets."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_hex(32)
    CORS_ORIGINS = ["http://localhost:8000", "http://127.0.0.1:8000"]


class ProductionConfig(BaseConfig):
    """Production settings loaded from environment variables."""

    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL") or _default_sqlite_uri()
    CORS_ORIGINS = _parse_cors_origins([])


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
