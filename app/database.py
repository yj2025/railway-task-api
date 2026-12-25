
import logging

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import ArgumentError

from app.config import DATABASE_URL

logger = logging.getLogger(__name__)


def _normalize_driver(drivername: str) -> str:
    supported_drivers = {
        "postgres",
        "postgresql",
        "postgresql+psycopg2",
        "postgresql+psycopg",
    }

    if drivername not in supported_drivers:
        raise ArgumentError("Unsupported database driver")

    return "postgresql+psycopg"


def create_db_engine() -> Engine | None:
    if not DATABASE_URL:
        return None

    raw_url = DATABASE_URL.strip()

    if not raw_url:
        return None

    try:
        url = make_url(raw_url)
        url = url.set(
            drivername=_normalize_driver(url.drivername)
        )

    except ArgumentError as exc:
        logger.error(
            "Invalid DATABASE_URL configuration: %s",
            type(exc).__name__,
        )
        return None

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=3,
        max_overflow=2,
        pool_timeout=10,
        connect_args={"connect_timeout": 5},
    )


engine: Engine | None = create_db_engine()
