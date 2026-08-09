import sqlite3
from datetime import datetime, timezone
from typing import Optional

from app.models.appointment import Appointment
from app.repositories.interfaces import AppointmentRepository


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SqliteAppointmentRepository(AppointmentRepository):
    def create(self, conn: sqlite3.Connection, lock_id: int) -> int:
        now = _now()
        cursor = conn.execute(
            "INSERT INTO appointment (lock_id, is_deleted, version, created_at, updated_at) "
            "VALUES (?, 0, 1, ?, ?)",
            (lock_id, now, now),
        )
        return cursor.lastrowid

    def get(self, conn: sqlite3.Connection, appointment_id: int) -> Optional[Appointment]:
        row = conn.execute("SELECT * FROM appointment WHERE id = ?", (appointment_id,)).fetchone()
        return Appointment.from_row(row) if row else None

    def get_by_lock(self, conn: sqlite3.Connection, lock_id: int) -> Optional[Appointment]:
        row = conn.execute("SELECT * FROM appointment WHERE lock_id = ?", (lock_id,)).fetchone()
        return Appointment.from_row(row) if row else None

    def get_active_by_request(self, conn: sqlite3.Connection, request_id: int) -> Optional[Appointment]:
        row = conn.execute(
            """SELECT a.* FROM appointment a
               JOIN appointment_request_lock l ON l.id = a.lock_id
               WHERE l.appointment_request_id = ? AND a.is_deleted = 0
               ORDER BY a.id DESC LIMIT 1""",
            (request_id,),
        ).fetchone()
        return Appointment.from_row(row) if row else None

    def repoint_lock(self, conn: sqlite3.Connection, appointment_id: int, new_lock_id: int,
                      expected_version: int) -> bool:
        cursor = conn.execute(
            """UPDATE appointment SET lock_id = ?, version = version + 1, updated_at = ?
               WHERE id = ? AND version = ? AND is_deleted = 0""",
            (new_lock_id, _now(), appointment_id, expected_version),
        )
        return cursor.rowcount == 1

    def soft_delete(self, conn: sqlite3.Connection, appointment_id: int, expected_version: int) -> bool:
        cursor = conn.execute(
            """UPDATE appointment SET is_deleted = 1, version = version + 1, updated_at = ?
               WHERE id = ? AND version = ? AND is_deleted = 0""",
            (_now(), appointment_id, expected_version),
        )
        return cursor.rowcount == 1
