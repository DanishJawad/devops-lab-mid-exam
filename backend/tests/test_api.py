"""API tests against a real Postgres (CI uses a service container). Set DATABASE_URL."""
import os

import psycopg
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("DATABASE_URL", "postgresql://notes:notes@localhost:5432/notes")

from app.main import MAX_NOTE_LENGTH, app  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_table():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("TRUNCATE notes RESTART IDENTITY")
    yield


def test_health_reports_database_connected():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"


def test_add_and_list_newest_first():
    client.post("/api/notes", json={"body": "first"})
    client.post("/api/notes", json={"body": "second"})
    assert [n["body"] for n in client.get("/api/notes").json()] == ["second", "first"]


def test_blank_and_too_long_notes_rejected():
    assert client.post("/api/notes", json={"body": "   "}).status_code == 422
    assert client.post("/api/notes", json={"body": "x" * (MAX_NOTE_LENGTH + 1)}).status_code == 422
    assert client.get("/api/notes").json() == []


def test_delete_note():
    nid = client.post("/api/notes", json={"body": "temp"}).json()["id"]
    assert client.delete(f"/api/notes/{nid}").status_code == 204
    assert client.delete(f"/api/notes/{nid}").status_code == 404
