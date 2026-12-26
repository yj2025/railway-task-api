from datetime import UTC, datetime

import pytest
from sqlalchemy import update

from app.database import engine
from app.models import Task


def create(client, **fields):
    response = client.post("/tasks", json={"title": "Task", **fields})
    assert response.status_code == 201, response.text
    return response.json()


def listing(client, **params):
    response = client.get("/tasks", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def ids(data):
    return [task["id"] for task in data["items"]]


def test_health(client):
    for path, expected in [
        ("/health", {"status": "ok"}),
        ("/health/db", {"status": "ok", "database": "connected", "result": 1}),
    ]:
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == expected


def test_crud(client):
    task = create(client, title="  Task  ", description="sample")
    path = f"/tasks/{task['id']}"
    assert task["title"] == "Task"
    assert task["description"] == "sample"
    assert task["status"] == "pending" and task["priority"] == 3
    assert task["created_at"] and task["updated_at"]
    response = client.get(path)
    assert response.status_code == 200 and response.json() == task

    response = client.patch(path, json={"status": "completed", "description": None})
    assert response.status_code == 200
    changed = response.json()
    assert changed["status"] == "completed" and changed["description"] is None
    assert changed["title"] == task["title"]
    assert client.get(path).json() == changed

    response = client.delete(path)
    assert response.status_code == 204 and response.content == b""
    assert client.get(path).status_code == 404
    assert client.delete(path).status_code == 404


@pytest.mark.parametrize("task_id, expected", [(-1, 422), (999, 404)])
@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_invalid_or_missing_task(client, task_id, expected, method):
    kwargs = {"json": {"priority": 1}} if method == "PATCH" else {}
    assert client.request(method, f"/tasks/{task_id}", **kwargs).status_code == expected


@pytest.mark.parametrize("field, value", [
    ("title", ""), ("title", "   "), ("title", "x" * 201),
    ("unknown", True), ("priority", 0), ("priority", 6), ("status", "invalid"),
])
def test_invalid_fields(client, field, value):
    task = create(client)
    path = f"/tasks/{task['id']}"
    payload = {field: value}
    for response in (
        client.post("/tasks", json={"title": "Task", **payload}),
        client.patch(path, json=payload),
    ):
        assert response.status_code == 422
        assert response.json()["detail"][0]["loc"] == ["body", field]
    assert client.get(path).json() == task
    assert listing(client)["total"] == 1


@pytest.mark.parametrize("payload", [{}, {"title": None}, {"priority": None}, {"status": None}])
def test_invalid_patch(client, payload):
    task = create(client)
    path = f"/tasks/{task['id']}"
    assert client.patch(path, json=payload).status_code == 422
    assert client.get(path).json() == task


def test_empty_page(client):
    assert listing(client) == {
        "items": [], "total": 0, "page": 1, "page_size": 10, "total_pages": 0,
    }


@pytest.fixture
def seeded(client):
    statuses = ("pending", "in_progress", "completed")
    for i in range(25):
        create(client, title=f"Task {i + 1}", status=statuses[i % 3], priority=i % 5 + 1)


def test_pagination(client, seeded):
    for page, expected in enumerate([range(1, 11), range(11, 21), range(21, 26), []], 1):
        data = listing(client, page=page)
        assert ids(data) == list(expected)
        assert (data["total"], data["page"], data["page_size"], data["total_pages"]) == (
            25, page, 10, 3,
        )


def test_filters(client, seeded):
    for status, start in [("pending", 1), ("in_progress", 2), ("completed", 3)]:
        data = listing(client, status=status)
        expected = list(range(start, 26, 3))
        assert ids(data) == expected and data["total"] == len(expected)
    data = listing(client, priority=5)
    assert ids(data) == [5, 10, 15, 20, 25] and data["total"] == 5
    data = listing(client, status="pending", priority=5)
    assert ids(data) == [10, 25] and data["total"] == 2
    data = listing(client, status="pending", page=100)
    assert data["items"] == [] and data["total"] == 9 and data["total_pages"] == 1


def test_priority_desc(client, seeded):
    items = listing(client, sort_by="priority", sort_order="desc", page_size=100)["items"]
    assert len(items) == 25
    assert items == sorted(items, key=lambda task: (-task["priority"], task["id"]))


@pytest.mark.parametrize("column, ascending, descending", [
    ("created_at", [2, 4, 1, 3], [3, 1, 2, 4]),
    ("updated_at", [3, 1, 4, 2], [2, 1, 4, 3]),
])
def test_timestamp_sort(client, column, ascending, descending):
    # Different orders for each column expose accidental sorting by the wrong field.
    for _ in range(4):
        create(client)
    with engine.begin() as conn:
        for task_id, (created, updated) in enumerate([(2, 5), (1, 6), (3, 4), (1, 5)], 1):
            conn.execute(
                update(Task).where(Task.id == task_id).values(
                    created_at=datetime(2026, 1, created, tzinfo=UTC),
                    updated_at=datetime(2026, 1, updated, tzinfo=UTC),
                )
            )
    for order, expected in [("asc", ascending), ("desc", descending)]:
        assert ids(listing(client, sort_by=column, sort_order=order)) == expected


@pytest.mark.parametrize("field, value", [
    ("page", 0), ("page", 100001), ("page_size", 0), ("page_size", 101),
    ("priority", 0), ("priority", 6), ("status", "invalid"),
    ("sort_by", "invalid"), ("sort_order", "invalid"),
])
def test_invalid_query(client, field, value):
    response = client.get("/tasks", params={field: value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", field]
