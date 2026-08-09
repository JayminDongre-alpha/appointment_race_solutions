import json
import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from app.repositories.interfaces import HistoryRepository


class SqliteHistoryRepository(HistoryRepository):
    def add(self, conn: sqlite3.Connection, *, appointment_request_id: int, action: str,
            actor_role: str, actor_id: Optional[int], old_value: Optional[str],
            new_value: Optional[str], metadata: Optional[dict]) -> None:
        conn.execute(
            """INSERT INTO appointment_history
               (appointment_request_id, action, actor_role, actor_id, old_value, new_value, metadata, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (appointment_request_id, action, actor_role, actor_id, old_value, new_value,
             json.dumps(metadata) if metadata else None, datetime.now(timezone.utc).isoformat()),
        )

    def list_for_request(self, conn: sqlite3.Connection, request_id: int) -> List[dict]:
        rows = conn.execute(
            "SELECT * FROM appointment_history WHERE appointment_request_id = ? ORDER BY id ASC",
            (request_id,),
        ).fetchall()
        results = []
        for r in rows:
            entry = dict(r)
            entry["metadata"] = json.loads(entry["metadata"]) if entry["metadata"] else None
            results.append(entry)
        return results
