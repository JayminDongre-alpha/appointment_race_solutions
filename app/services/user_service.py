from typing import List

from app.db.connection import get_connection, write_transaction
from app.models.patient import Patient
from app.models.provider import Provider
from app.repositories.interfaces import UserRepository


class UserService:
    """Backs the CLI's `create-user` command and the role switcher's identity
    dropdown. Deliberately has no HTTP-facing create endpoint - no signup page
    per instruction, users are provisioned out of band."""

    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    def create_patient(self, name: str, contact: str) -> Patient:
        with write_transaction() as conn:
            return self.user_repo.create_patient(conn, name, contact)

    def create_provider(self, name: str, specialty: str, contact: str) -> Provider:
        with write_transaction() as conn:
            return self.user_repo.create_provider(conn, name, specialty, contact)

    def list_patients(self) -> List[Patient]:
        conn = get_connection()
        try:
            return self.user_repo.list_patients(conn)
        finally:
            conn.close()

    def list_providers(self) -> List[Provider]:
        conn = get_connection()
        try:
            return self.user_repo.list_providers(conn)
        finally:
            conn.close()
