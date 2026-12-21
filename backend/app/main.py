"""Lab Notes API. In the mid-term this app rendered its own HTML; for the final it is the backend tier only."""
import os
import socket

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

DATABASE_URL = os.environ.get("DATABASE_URL", "")
MAX_NOTE_LENGTH = 500

app = FastAPI(title="Lab Notes API")


class NewNote(BaseModel):
    body: str


def get_conn() -> psycopg.Connection:
    # Connect per request with a short timeout: if Postgres is not up yet the
    # API answers 503 instead of crashing (same rule as the mid-term app).
    return psycopg.connect(DATABASE_URL, connect_timeout=3)


def row_to_note(r) -> dict:
    return {"id": r[0], "body": r[1], "created_at": r[2].isoformat()}


@app.get("/api/health")
def health():
    # Kubernetes readiness probes call this: 503 keeps the pod out of the Service.
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        return JSONResponse({"status": "db_unreachable"}, status_code=503)
    # host shows which backend container/pod answered (the mid-term showed the EC2 instance).
    return {"status": "ok", "database": "connected", "host": socket.gethostname()}


@app.get("/api/notes")
def list_notes():
    try:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT id, body, created_at FROM notes ORDER BY id DESC LIMIT 50"
            ).fetchall()
    except psycopg.Error:
        raise HTTPException(503, "Can't reach the database.")
    return [row_to_note(r) for r in rows]


@app.post("/api/notes", status_code=201)
def add_note(note: NewNote):
    body = note.body.strip()
    if not body or len(body) > MAX_NOTE_LENGTH:
        raise HTTPException(422, f"A note must be 1 to {MAX_NOTE_LENGTH} characters.")
    try:
        with get_conn() as conn:
            row = conn.execute(
                "INSERT INTO notes (body) VALUES (%s) RETURNING id, body, created_at",
                (body,),
            ).fetchone()
    except psycopg.Error:
        raise HTTPException(503, "The note wasn't saved because the database is unreachable.")
    return row_to_note(row)


@app.delete("/api/notes/{note_id}", status_code=204)
def delete_note(note_id: int):
    try:
        with get_conn() as conn:
            deleted = conn.execute("DELETE FROM notes WHERE id = %s", (note_id,)).rowcount
    except psycopg.Error:
        raise HTTPException(503, "Can't reach the database.")
    if deleted == 0:
        raise HTTPException(404, "Note not found.")
