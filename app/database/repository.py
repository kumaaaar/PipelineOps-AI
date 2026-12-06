"""SQLite persistence for local triage records."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import SQLITE_PATH


def _connect(path: Path = SQLITE_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30)
    connection.row_factory = sqlite3.Row
    return connection


@contextmanager
def _managed_connection(path: Path = SQLITE_PATH):
    conn = _connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def initialize_database(path: Path = SQLITE_PATH) -> None:
    with _managed_connection(path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                raw_log TEXT NOT NULL,
                job_name TEXT,
                error_code TEXT,
                failure_category TEXT,
                status TEXT NOT NULL,
                diagnosis TEXT,
                proposed_action TEXT,
                tool_evidence TEXT,
                retrieved_documents TEXT,
                approval_note TEXT,
                action_result TEXT,
                confirmed_root_cause TEXT,
                confirmed_resolution TEXT,
                reviewer_name TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        # Small migration so a database created by v1 keeps working.
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(incidents)")}
        for column in ("classification_method", "route"):
            if column not in existing:
                conn.execute(f"ALTER TABLE incidents ADD COLUMN {column} TEXT")


def save_triage(state: dict[str, Any], status: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with _managed_connection() as conn:
        conn.execute("""
            INSERT INTO incidents (
                incident_id, raw_log, job_name, error_code, failure_category,
                status, diagnosis, proposed_action, tool_evidence,
                retrieved_documents, approval_note, action_result,
                classification_method, route,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(incident_id) DO UPDATE SET
                job_name=excluded.job_name,
                error_code=excluded.error_code,
                failure_category=excluded.failure_category,
                status=excluded.status,
                diagnosis=excluded.diagnosis,
                proposed_action=excluded.proposed_action,
                tool_evidence=excluded.tool_evidence,
                retrieved_documents=excluded.retrieved_documents,
                approval_note=excluded.approval_note,
                action_result=excluded.action_result,
                classification_method=excluded.classification_method,
                route=excluded.route,
                updated_at=excluded.updated_at
        """, (
            state["incident_id"], state.get("raw_log", ""),
            state.get("job_name"), state.get("error_code"),
            state.get("failure_category"), status, state.get("diagnosis"),
            state.get("proposed_action"), json.dumps(state.get("tool_evidence", {})),
            json.dumps(state.get("retrieved_documents", [])),
            state.get("approval_note"), json.dumps(state.get("action_result")),
            state.get("classification_method"), json.dumps(state.get("route", [])),
            now, now,
        ))


def get_incident(incident_id: str) -> dict[str, Any] | None:
    with _managed_connection() as conn:
        row = conn.execute(
            "SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)
        ).fetchone()
    return _row_to_dict(row) if row else None


def list_incidents(limit: int = 20) -> list[dict[str, Any]]:
    with _managed_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [_row_to_dict(row) for row in rows]


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    result = dict(row)
    for key in ("tool_evidence", "retrieved_documents", "action_result", "route"):
        if result.get(key):
            try:
                result[key] = json.loads(result[key])
            except json.JSONDecodeError:
                pass
    return result


def save_resolution(
    incident_id: str,
    confirmed_root_cause: str,
    confirmed_resolution: str,
    reviewer_name: str,
) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc).isoformat()
    with _managed_connection() as conn:
        cursor = conn.execute("""
            UPDATE incidents
            SET status='RESOLVED', confirmed_root_cause=?, confirmed_resolution=?,
                reviewer_name=?, updated_at=?
            WHERE incident_id=?
        """, (
            confirmed_root_cause, confirmed_resolution, reviewer_name,
            now, incident_id,
        ))
        if cursor.rowcount == 0:
            return None
    return get_incident(incident_id)
