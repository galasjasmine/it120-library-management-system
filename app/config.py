"""Application configuration, read from environment variables.

Nothing secret is hard-coded here: passwords and keys come from the
environment (a local .env file that is NOT committed, or Docker Compose).
"""
import os
from decimal import Decimal
from urllib.parse import quote_plus


def _database_url() -> str:
    """Build the SQLAlchemy URL from DATABASE_URL or the POSTGRES_* variables."""
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    user = os.getenv("POSTGRES_USER", "library")
    password = quote_plus(os.getenv("POSTGRES_PASSWORD", ""))
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    name = os.getenv("POSTGRES_DB", "library")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{name}"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-not-for-production")
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Library business rules (can be changed per deployment without code changes)
    LOAN_DAYS = int(os.getenv("LOAN_DAYS", "14"))
    MAX_ACTIVE_LOANS = int(os.getenv("MAX_ACTIVE_LOANS", "3"))
    FINE_PER_DAY = Decimal(os.getenv("FINE_PER_DAY", "5.00"))

    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
