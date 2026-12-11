"""SQLite storage for docket issues."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STATE_OPEN = "open"
STATE_SETTLED = "settled"
STATES = (STATE_OPEN, STATE_SETTLED)
MAX_TEXT = 5000
MAX_PROJECT = 100

_SCHEMA = """
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    project TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'open' CHECK (state IN ('open', 'settled')),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS issues_board
    ON issues (state, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS issues_project
    ON issues (project, state);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(db_path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: Path | str) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as conn:
        conn.executescript(_SCHEMA)


def validate_text(text: object) -> str:
    if not isinstance(text, str):
        raise ValueError("Issue text must be a string.")
    value = text.strip()
    if not value:
        raise ValueError("Issue text is required.")
    if len(value) > MAX_TEXT:
        raise ValueError(f"Issue text must be {MAX_TEXT:,} characters or fewer.")
    return value


def validate_project(project: object) -> str:
    if not isinstance(project, str):
        raise ValueError("Project must be a string.")
    value = project.strip()
    if not value:
        raise ValueError("Project is required.")
    if len(value) > MAX_PROJECT:
        raise ValueError(f"Project must be {MAX_PROJECT} characters or fewer.")
    if "/" in value or "\\" in value or "\x00" in value:
        raise ValueError("Project must be a direct directory name.")
    return value


def validate_state(state: object) -> str:
    if state not in STATES:
        raise ValueError("State must be 'open' or 'settled'.")
    return state


def _issue(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row is not None else None


def create_issue(
    conn: sqlite3.Connection,
    *,
    text: str,
    project: str,
    state: str = STATE_OPEN,
) -> dict:
    text = validate_text(text)
    project = validate_project(project)
    state = validate_state(state)
    stamp = utcnow()
    cur = conn.execute(
        "INSERT INTO issues (text, project, state, created_at, updated_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (text, project, state, stamp, stamp),
    )
    conn.commit()
    return get_issue(conn, cur.lastrowid)


def get_issue(conn: sqlite3.Connection, issue_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM issues WHERE id = ?", (issue_id,)).fetchone()
    return _issue(row)


def list_issues(
    conn: sqlite3.Connection,
    *,
    project: str | None = None,
    state: str = STATE_OPEN,
) -> list[dict]:
    if state not in (*STATES, "all"):
        raise ValueError("State filter must be 'open', 'settled' or 'all'.")
    sql = "SELECT * FROM issues"
    clauses = []
    params: list[object] = []
    if state != "all":
        clauses.append("state = ?")
        params.append(state)
    if project is not None:
        clauses.append("project = ?")
        params.append(project)
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC, id DESC"
    return [dict(row) for row in conn.execute(sql, params)]


def update_issue(
    conn: sqlite3.Connection,
    issue_id: int,
    *,
    text: str | None = None,
    project: str | None = None,
    state: str | None = None,
) -> dict | None:
    if text is None and project is None and state is None:
        raise ValueError("No fields to update.")
    current = get_issue(conn, issue_id)
    if current is None:
        return None

    changes: dict[str, str] = {}
    if text is not None:
        changes["text"] = validate_text(text)
    if project is not None:
        changes["project"] = validate_project(project)
    if state is not None:
        changes["state"] = validate_state(state)

    if all(current[field] == value for field, value in changes.items()):
        return current

    assignments = ", ".join(f"{field} = ?" for field in changes)
    params = [*changes.values(), utcnow(), issue_id]
    conn.execute(
        f"UPDATE issues SET {assignments}, updated_at = ? WHERE id = ?",
        params,
    )
    conn.commit()
    return get_issue(conn, issue_id)


def delete_issue(conn: sqlite3.Connection, issue_id: int) -> bool:
    cur = conn.execute("DELETE FROM issues WHERE id = ?", (issue_id,))
    conn.commit()
    return cur.rowcount > 0


def project_counts(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT project AS name,"
        " SUM(state = 'open') AS open,"
        " SUM(state = 'settled') AS settled"
        " FROM issues GROUP BY project"
        " ORDER BY open DESC, project COLLATE NOCASE ASC"
    ).fetchall()
    return [
        {"name": row["name"], "open": int(row["open"]), "settled": int(row["settled"])}
        for row in rows
    ]
