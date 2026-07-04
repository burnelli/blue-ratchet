"""Raw-SQL SQLite layer for Prosthesis V0. No ORM. Ledger is append-only:
no UPDATE or DELETE helper exists for it, ever."""

import os
import sqlite3
from pathlib import Path
from typing import Any, Sequence

DB_PATH = os.environ.get("DB_PATH", "prosthesis.db")
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def connect(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Open the DB, enable WAL + foreign keys, ensure schema exists."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()
    return conn


def execute(conn: sqlite3.Connection, query: str, params: Sequence[Any] = ()) -> int:
    """Run an INSERT/UPDATE/DELETE (not for ledger). Returns lastrowid."""
    cur = conn.execute(query, params)
    conn.commit()
    return cur.lastrowid


def fetchone(conn: sqlite3.Connection, query: str, params: Sequence[Any] = ()) -> sqlite3.Row | None:
    cur = conn.execute(query, params)
    return cur.fetchone()


def fetchall(conn: sqlite3.Connection, query: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
    cur = conn.execute(query, params)
    return cur.fetchall()


# --- users ---

def insert_user(conn: sqlite3.Connection, telegram_id: int, api_key_enc: bytes,
                 tz: str, interrupt_time: str, review_day: int, created_at: str) -> int:
    return execute(
        conn,
        "INSERT INTO users (telegram_id, api_key_enc, tz, interrupt_time, review_day, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (telegram_id, api_key_enc, tz, interrupt_time, review_day, created_at),
    )


def get_user_by_telegram_id(conn: sqlite3.Connection, telegram_id: int) -> sqlite3.Row | None:
    return fetchone(conn, "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))


def get_all_users(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return fetchall(conn, "SELECT * FROM users")


def update_user(conn: sqlite3.Connection, user_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    params = (*fields.values(), user_id)
    execute(conn, f"UPDATE users SET {cols} WHERE id = ?", params)


def delete_user(conn: sqlite3.Connection, user_id: int) -> None:
    execute(conn, "DELETE FROM users WHERE id = ?", (user_id,))


# --- projects ---

def insert_project(conn: sqlite3.Connection, user_id: int, name: str,
                    status: str = "active", last_touched: str | None = None) -> int:
    return execute(
        conn,
        "INSERT INTO projects (user_id, name, status, last_touched) VALUES (?, ?, ?, ?)",
        (user_id, name, status, last_touched),
    )


def get_project(conn: sqlite3.Connection, user_id: int, project_id: int) -> sqlite3.Row | None:
    return fetchone(
        conn, "SELECT * FROM projects WHERE user_id = ? AND id = ?", (user_id, project_id)
    )


def get_project_by_name(conn: sqlite3.Connection, user_id: int, name: str) -> sqlite3.Row | None:
    return fetchone(
        conn, "SELECT * FROM projects WHERE user_id = ? AND name = ?", (user_id, name)
    )


def get_projects_for_user(conn: sqlite3.Connection, user_id: int,
                           status: str | None = None) -> list[sqlite3.Row]:
    if status is None:
        return fetchall(conn, "SELECT * FROM projects WHERE user_id = ?", (user_id,))
    return fetchall(
        conn, "SELECT * FROM projects WHERE user_id = ? AND status = ?", (user_id, status)
    )


def update_project(conn: sqlite3.Connection, user_id: int, project_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    params = (*fields.values(), user_id, project_id)
    execute(conn, f"UPDATE projects SET {cols} WHERE user_id = ? AND id = ?", params)


def delete_project(conn: sqlite3.Connection, user_id: int, project_id: int) -> None:
    execute(conn, "DELETE FROM projects WHERE user_id = ? AND id = ?", (user_id, project_id))


# --- ledger (append-only: insert + read only, no update/delete) ---

def insert_ledger_entry(conn: sqlite3.Connection, user_id: int, project_id: int | None,
                         ts: str, type_: str, content: str) -> int:
    return execute(
        conn,
        "INSERT INTO ledger (user_id, project_id, ts, type, content) VALUES (?, ?, ?, ?, ?)",
        (user_id, project_id, ts, type_, content),
    )


def get_ledger_for_project(conn: sqlite3.Connection, user_id: int, project_id: int,
                            limit: int = 30) -> list[sqlite3.Row]:
    return fetchall(
        conn,
        "SELECT * FROM ledger WHERE user_id = ? AND project_id = ? "
        "ORDER BY ts DESC LIMIT ?",
        (user_id, project_id, limit),
    )


def get_ledger_for_user(conn: sqlite3.Connection, user_id: int, since_ts: str | None = None) -> list[sqlite3.Row]:
    if since_ts is None:
        return fetchall(
            conn, "SELECT * FROM ledger WHERE user_id = ? ORDER BY ts DESC", (user_id,)
        )
    return fetchall(
        conn,
        "SELECT * FROM ledger WHERE user_id = ? AND ts >= ? ORDER BY ts DESC",
        (user_id, since_ts),
    )


# --- actions ---

def insert_action(conn: sqlite3.Connection, user_id: int, project_id: int, content: str,
                   est_minutes: int = 40, status: str = "queued") -> int:
    return execute(
        conn,
        "INSERT INTO actions (user_id, project_id, content, est_minutes, status) "
        "VALUES (?, ?, ?, ?, ?)",
        (user_id, project_id, content, est_minutes, status),
    )


def get_action(conn: sqlite3.Connection, user_id: int, action_id: int) -> sqlite3.Row | None:
    return fetchone(
        conn, "SELECT * FROM actions WHERE user_id = ? AND id = ?", (user_id, action_id)
    )


def get_actions_for_user(conn: sqlite3.Connection, user_id: int,
                          status: str | None = None) -> list[sqlite3.Row]:
    if status is None:
        return fetchall(conn, "SELECT * FROM actions WHERE user_id = ?", (user_id,))
    return fetchall(
        conn, "SELECT * FROM actions WHERE user_id = ? AND status = ?", (user_id, status)
    )


def update_action(conn: sqlite3.Connection, user_id: int, action_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    params = (*fields.values(), user_id, action_id)
    execute(conn, f"UPDATE actions SET {cols} WHERE user_id = ? AND id = ?", params)


def delete_action(conn: sqlite3.Connection, user_id: int, action_id: int) -> None:
    execute(conn, "DELETE FROM actions WHERE user_id = ? AND id = ?", (user_id, action_id))


# --- sessions ---

def insert_session(conn: sqlite3.Connection, user_id: int, project_id: int, action_id: int,
                    started_at: str, ends_at: str, state: str = "open") -> int:
    return execute(
        conn,
        "INSERT INTO sessions (user_id, project_id, action_id, started_at, ends_at, state) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, project_id, action_id, started_at, ends_at, state),
    )


def get_session(conn: sqlite3.Connection, user_id: int, session_id: int) -> sqlite3.Row | None:
    return fetchone(
        conn, "SELECT * FROM sessions WHERE user_id = ? AND id = ?", (user_id, session_id)
    )


def get_open_sessions(conn: sqlite3.Connection, user_id: int | None = None) -> list[sqlite3.Row]:
    if user_id is None:
        return fetchall(conn, "SELECT * FROM sessions WHERE state != 'closed'")
    return fetchall(
        conn, "SELECT * FROM sessions WHERE user_id = ? AND state != 'closed'", (user_id,)
    )


def update_session(conn: sqlite3.Connection, user_id: int, session_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join(f"{k} = ?" for k in fields)
    params = (*fields.values(), user_id, session_id)
    execute(conn, f"UPDATE sessions SET {cols} WHERE user_id = ? AND id = ?", params)


def delete_session(conn: sqlite3.Connection, user_id: int, session_id: int) -> None:
    execute(conn, "DELETE FROM sessions WHERE user_id = ? AND id = ?", (user_id, session_id))
