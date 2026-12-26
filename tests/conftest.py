import os
import secrets
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def configure_test_database():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        raise RuntimeError("TEST_DATABASE_URL is required")
    try:
        parsed = make_url(url)
    except (ValueError, TypeError, ArgumentError):
        raise RuntimeError("Invalid test database URL") from None
    if (
        parsed.drivername != "postgresql+psycopg"
        or parsed.host != "127.0.0.1"
        or parsed.port != 5434
        or parsed.database != "taskdb_test"
        or parsed.query
        or os.getenv("PYTEST_XDIST_WORKER")
    ):
        raise RuntimeError("Refusing non-test database or parallel execution")

    # Prevent libpq overrides and project .env values from redirecting connections.
    for key in ("PGHOSTADDR", "PGSERVICE", "PGSERVICEFILE"):
        os.environ.pop(key, None)
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    os.environ["DATABASE_URL"] = url
    return parsed


test_url = configure_test_database()
os.environ["TASK_API_KEY"] = secrets.token_urlsafe(32)
os.environ["APP_ENV"] = "development"
os.environ.pop("RAILWAY_ENVIRONMENT_NAME", None)

# The application constructs its engine at import time.
from app.database import engine
from app.main import app


def verify_database(conn):
    if conn.scalar(text("SELECT current_database()")) != "taskdb_test":
        raise RuntimeError("Unexpected connected database")


@pytest.fixture(scope="session", autouse=True)
def migrate():
    if engine is None or engine.url != test_url:
        raise RuntimeError("Unexpected application engine")
    try:
        with engine.connect() as conn:
            verify_database(conn)
        for args in (("upgrade", "head"), ("check",)):
            subprocess.run([sys.executable, "-m", "alembic", *args], check=True)
        yield
    finally:
        engine.dispose()


def reset_tasks():
    with engine.begin() as conn:
        verify_database(conn)
        conn.execute(text("TRUNCATE TABLE tasks RESTART IDENTITY"))


@pytest.fixture(autouse=True)
def clean_tasks(migrate):
    reset_tasks()
    try:
        yield
    finally:
        reset_tasks()


@pytest.fixture
def anonymous_client(clean_tasks):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def client(clean_tasks):
    with TestClient(app, headers={"X-API-Key": os.environ["TASK_API_KEY"]}) as test_client:
        yield test_client
