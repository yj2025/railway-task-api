import os
import subprocess
import sys

import pytest
from fastapi import HTTPException

from app import config
from app.security import require_api_key


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "incorrect"}], ids=["missing", "wrong"])
@pytest.mark.parametrize("method, path, payload", [
    ("GET", "/tasks", None),
    ("GET", "/tasks/1", None),
    ("POST", "/tasks", {"title": "unauthorized"}),
    ("PATCH", "/tasks/1", {"title": "modified"}),
    ("DELETE", "/tasks/1", None),
    ("GET", "/health/db", None),
])
def test_unauthorized_requests_preserve_data(
    client, anonymous_client, headers, method, path, payload
):
    created = client.post("/tasks", json={"title": "original"})
    assert created.status_code == 201
    assert created.json()["id"] == 1

    response = anonymous_client.request(method, path, headers=headers, json=payload)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "APIKey"
    assert response.json() == {"detail": "Invalid or missing API key"}
    assert client.get("/tasks").json()["items"] == [created.json()]


@pytest.mark.parametrize("key", [None, "", "   "], ids=["unset", "empty", "blank"])
def test_server_key_required(client, anonymous_client, monkeypatch, key):
    with monkeypatch.context() as patch:
        patch.setattr(config, "TASK_API_KEY", key)
        for requester in (client, anonymous_client):
            for response in (
                requester.get("/tasks"),
                requester.post("/tasks", json={"title": "blocked"}),
                requester.get("/health/db"),
            ):
                assert response.status_code == 503
                assert response.json() == {"detail": "Authentication unavailable"}
        assert anonymous_client.get("/health").status_code == 200
    assert client.get("/tasks").json()["total"] == 0


def test_query_parameter_cannot_authenticate(anonymous_client, monkeypatch):
    # Use a dummy value so no generated credential appears in a request URL.
    monkeypatch.setattr(config, "TASK_API_KEY", "query-probe")
    response = anonymous_client.get("/tasks", params={"X-API-Key": "query-probe"})
    assert response.status_code == 401


def test_non_ascii_input_is_rejected():
    with pytest.raises(HTTPException) as error:
        require_api_key("잘못된 입력")
    assert error.value.status_code == 401


def test_public_health_and_root(anonymous_client):
    health = anonymous_client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}
    root = anonymous_client.get("/")
    assert root.status_code == 200
    assert set(root.json()) == {"message", "service", "version", "environment", "release"}
    assert config.TASK_API_KEY not in root.text


def test_development_docs(anonymous_client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert anonymous_client.get(path).status_code == 200
    schema = anonymous_client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["APIKeyHeader"]["name"] == "X-API-Key"
    assert "security" not in schema["paths"]["/health"]["get"]
    for path in ("/tasks", "/tasks/{task_id}", "/health/db"):
        for operation in schema["paths"][path].values():
            assert operation["security"] == [{"APIKeyHeader": []}]


@pytest.mark.parametrize("environment", [
    {"APP_ENV": "production"},
    {"RAILWAY_ENVIRONMENT_NAME": "production"},
], ids=["production", "railway"])
def test_production_disables_docs_and_debug(environment):
    # Import a fresh app with production flags and the isolated test DB settings.
    subprocess.run(
        [sys.executable, "-c", """
from fastapi.testclient import TestClient
from app.main import app

assert not app.debug
with TestClient(app) as client:
    for path in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404
    assert client.get("/health").status_code == 200
    assert client.get("/tasks").status_code == 401
"""],
        env={**os.environ, **environment, "APP_DEBUG": "true"},
        check=True,
    )
