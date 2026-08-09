import sqlite3
from datetime import datetime, timezone
from typing import List, Optional

from app.models.patient import Patient
from app.models.provider import Provider
from app.repositories.interfaces import UserRepository


class SqliteUserRepository(UserRepository):
    def create_patient(self, conn: sqlite3.Connection, name: str, contact: str) -> Patient:
        now = datetime.now(timezone.utc).isoformat()
        cursor = conn.execute(
            "INSERT INTO patient (name, contact, created_at) VALUES (?, ?, ?)", (name, contact, now)
        )
        return self.get_patient(conn, cursor.lastrowid)

    def create_provider(self, conn: sqlite3.Connection, name: str, specialty: str, contact: str) -> Provider:
        now = datetime.now(timezone.utc).isoformat()
        cursor = conn.execute(
            "INSERT INTO provider (name, specialty, contact, created_at) VALUES (?, ?, ?, ?)",
            (name, specialty, contact, now),
        )
        return self.get_provider(conn, cursor.lastrowid)

    def list_patients(self, conn: sqlite3.Connection) -> List[Patient]:
        rows = conn.execute("SELECT * FROM patient ORDER BY name").fetchall()
        return [Patient.from_row(r) for r in rows]

    def list_providers(self, conn: sqlite3.Connection) -> List[Provider]:
        rows = conn.execute("SELECT * FROM provider ORDER BY name").fetchall()
        return [Provider.from_row(r) for r in rows]

    def get_patient(self, conn: sqlite3.Connection, patient_id: int) -> Optional[Patient]:
        row = conn.execute("SELECT * FROM patient WHERE id = ?", (patient_id,)).fetchone()
        return Patient.from_row(row) if row else None

    def get_provider(self, conn: sqlite3.Connection, provider_id: int) -> Optional[Provider]:
        row = conn.execute("SELECT * FROM provider WHERE id = ?", (provider_id,)).fetchone()
        return Provider.from_row(row) if row else None
