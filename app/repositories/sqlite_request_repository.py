import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from app.models.appointment_request import AppointmentRequest
from app.repositories.interfaces import RequestRepository


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class SqliteRequestRepository(RequestRepository):
    def create(self, conn: sqlite3.Connection, *, patient_id: int, provider_id: int,
               appointment_type: str, requested_start_at: str, duration_minutes: int,
               reason: str) -> AppointmentRequest:
        now = _now()
        cursor = conn.execute(
            """INSERT INTO appointment_request
               (patient_id, provider_id, appointment_type, requested_start_at,
                duration_minutes, reason, status, version, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, 'pending', 1, ?, ?)""",
            (patient_id, provider_id, appointment_type, requested_start_at,
             duration_minutes, reason, now, now),
        )
        return self.get(conn, cursor.lastrowid)

    def get(self, conn: sqlite3.Connection, request_id: int) -> Optional[AppointmentRequest]:
        row = conn.execute("SELECT * FROM appointment_request WHERE id = ?", (request_id,)).fetchone()
        return AppointmentRequest.from_row(row) if row else None

    def list_for_patient(self, conn: sqlite3.Connection, patient_id: int) -> List[AppointmentRequest]:
        rows = conn.execute(
            "SELECT * FROM appointment_request WHERE patient_id = ? ORDER BY requested_start_at",
            (patient_id,),
        ).fetchall()
        return [AppointmentRequest.from_row(r) for r in rows]

    def list_for_provider(self, conn: sqlite3.Connection, provider_id: int) -> List[AppointmentRequest]:
        rows = conn.execute(
            "SELECT * FROM appointment_request WHERE provider_id = ? ORDER BY requested_start_at",
            (provider_id,),
        ).fetchall()
        return [AppointmentRequest.from_row(r) for r in rows]

    def update_status(self, conn: sqlite3.Connection, request_id: int, expected_version: int,
                       new_status: str) -> bool:
        cursor = conn.execute(
            """UPDATE appointment_request
               SET status = ?, version = version + 1, updated_at = ?
               WHERE id = ? AND version = ?""",
            (new_status, _now(), request_id, expected_version),
        )
        return cursor.rowcount == 1

    def list_pending_siblings(self, conn: sqlite3.Connection, provider_id: int, slot_start_at: str,
                               exclude_request_id: int) -> List[AppointmentRequest]:
        rows = conn.execute(
            """SELECT * FROM appointment_request
               WHERE provider_id = ? AND requested_start_at = ? AND status = 'pending' AND id != ?""",
            (provider_id, slot_start_at, exclude_request_id),
        ).fetchall()
        return [AppointmentRequest.from_row(r) for r in rows]
