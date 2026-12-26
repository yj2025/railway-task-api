from unittest.mock import Mock

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, TimeoutError as SQLAlchemyTimeoutError

from app import crud
from app.models import Task


def assert_error(response, status, detail):
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    for marker in ("private_marker", "nonexistent_phase057_table", "SELECT", "INSERT"):
        assert marker not in response.text


def test_integrity_handler(client, monkeypatch):
    rollback = Mock()

    def invalid(db, data):
        rollback.side_effect = db.rollback
        monkeypatch.setattr(db, "rollback", rollback)
        db.add(Task(title="private_marker", priority=10))
        db.commit()

    with monkeypatch.context() as patch:
        patch.setattr(crud, "create_task", invalid)
        response = client.post("/tasks", json={"title": "valid request"})
    assert_error(response, 409, "Database constraint violation")
    rollback.assert_called_once_with()
    assert client.get("/tasks").json()["total"] == 0
    assert client.post("/tasks", json={"title": "recovered"}).status_code == 201


def test_programming_handler(client, monkeypatch):
    def invalid(db, **kwargs):
        db.execute(text("SELECT * FROM nonexistent_phase057_table"))

    with monkeypatch.context() as patch:
        patch.setattr(crud, "get_tasks", invalid)
        response = client.get("/tasks")
    assert_error(response, 500, "Internal database error")
    assert client.get("/tasks").status_code == 200


@pytest.mark.parametrize("error", [
    OperationalError("SELECT private_marker", {}, RuntimeError("private_marker")),
    SQLAlchemyTimeoutError("private_marker"),
], ids=["operational", "timeout"])
def test_simulated_unavailability(client, monkeypatch, error):
    def unavailable(db, **kwargs):
        raise error

    with monkeypatch.context() as patch:
        patch.setattr(crud, "get_tasks", unavailable)
        response = client.get("/tasks")
    assert_error(response, 503, "Database temporarily unavailable")
    assert client.get("/tasks").status_code == 200
