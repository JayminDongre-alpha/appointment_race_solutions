import contextlib
import sqlite3
from pathlib import Path

from app.config import settings


def _configure(conn: sqlite3.Connection) -> sqlite3.Connection:
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {settings.busy_timeout_ms}")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_connection() -> sqlite3.Connection:
    """One connection per call.

    SQLite connections cannot safely be shared across threads, and write
    transactions each need their own connection for BEGIN IMMEDIATE to provide
    real cross-request serialization (see Problem 4) rather than relying on an
    in-process lock that would stop being sufficient under multiple workers.
    isolation_level=None puts the connection in autocommit mode so we control
    BEGIN/COMMIT/ROLLBACK explicitly.
    """
    conn = sqlite3.connect(settings.db_path, isolation_level=None, check_same_thread=True)
    return _configure(conn)


@contextlib.contextmanager
def write_transaction():
    """Opens BEGIN IMMEDIATE; commits on success, rolls back on any exception."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    conn = get_connection()
    try:
        schema_path = Path(__file__).parent / "schema.sql"
        conn.executescript(schema_path.read_text())
    finally:
        conn.close()
