import sqlite3
from datetime import datetime, timezone
from typing import Optional

from app.models.appointment_request_lock import AppointmentRequestLock
from app.repositories.interfaces import LockRepository


class SqliteLockRepository(LockRepository):
    def insert_locked(self, conn: sqlite3.Connection, *, request_id: int, provider_id: int,
                       slot_start_at: str) -> int:
        # The partial UNIQUE index (provider_id, slot_start_at) WHERE status='locked'
        # is what makes this raise sqlite3.IntegrityError on conflict - the guarantee
        # lives here, in the database, not in whatever check ran before this call.
        cursor = conn.execute(
            """INSERT INTO appointment_request_lock
               (appointment_request_id, provider_id, slot_start_at, status, created_at)
               VALUES (?, ?, ?, 'locked', ?)""",
            (request_id, provider_id, slot_start_at, datetime.now(timezone.utc).isoformat()),
        )
        return cursor.lastrowid

    def release(self, conn: sqlite3.Connection, lock_id: int) -> None:
        conn.execute("UPDATE appointment_request_lock SET status = 'open' WHERE id = ?", (lock_id,))

    def get(self, conn: sqlite3.Connection, lock_id: int) -> Optional[AppointmentRequestLock]:
        row = conn.execute("SELECT * FROM appointment_request_lock WHERE id = ?", (lock_id,)).fetchone()
        return AppointmentRequestLock.from_row(row) if row else None
