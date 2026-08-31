import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = "chat_sessions.db"


@contextmanager
def _conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                job_id TEXT,
                status TEXT,
                execution_output TEXT,
                created_at TEXT NOT NULL
            )
            """
        )


def _now():
    return datetime.now(timezone.utc).isoformat()


def create_session(title: str) -> str:
    session_id = str(uuid.uuid4())
    title = title.strip().replace("\n", " ")
    if len(title) > 60:
        title = title[:57] + "..."
    with _conn() as conn:
        conn.execute(
            "INSERT INTO sessions (id, title, created_at) VALUES (?, ?, ?)",
            (session_id, title or "New chat", _now()),
        )
    return session_id


def list_sessions():
    with _conn() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM sessions ORDER BY created_at DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def add_message(session_id: str, role: str, content: str, job_id: str = None, status: str = None) -> int:
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO messages (session_id, role, content, job_id, status, execution_output, created_at)
            VALUES (?, ?, ?, ?, ?, NULL, ?)
            """,
            (session_id, role, content, job_id, status, _now()),
        )
        return cur.lastrowid


def get_messages(session_id: str):
    with _conn() as conn:
        rows = conn.execute(
            """
            SELECT id, role, content, job_id, status, execution_output, created_at
            FROM messages WHERE session_id = ? ORDER BY id ASC
            """,
            (session_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def finalize_message(message_id: int, status: str, content: str, execution_output: str = None):
    with _conn() as conn:
        conn.execute(
            "UPDATE messages SET status = ?, content = ?, execution_output = ? WHERE id = ?",
            (status, content, execution_output, message_id),
        )


def has_pending_job(session_id: str) -> bool:
    with _conn() as conn:
        row = conn.execute(
            """
            SELECT 1 FROM messages
            WHERE session_id = ? AND job_id IS NOT NULL AND status = 'PROGRESS'
            LIMIT 1
            """,
            (session_id,),
        ).fetchone()
    return row is not None
