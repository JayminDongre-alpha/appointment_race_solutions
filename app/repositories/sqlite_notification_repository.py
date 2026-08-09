import sqlite3
from datetime import datetime, timezone
from typing import List

from app.repositories.interfaces import NotificationRepository


class SqliteNotificationRepository(NotificationRepository):
    def add(self, conn: sqlite3.Connection, *, appointment_request_id: int, channel: str,
            recipient: str, message: str, status: str) -> None:
        conn.execute(
            """INSERT INTO notification_log
               (appointment_request_id, channel, recipient, message, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (appointment_request_id, channel, recipient, message, status,
             datetime.now(timezone.utc).isoformat()),
        )

    def list_recent(self, conn: sqlite3.Connection, limit: int = 20) -> List[dict]:
        rows = conn.execute(
            "SELECT * FROM notification_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
