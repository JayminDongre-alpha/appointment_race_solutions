"""Abstract repository interfaces. Services depend on these, never on sqlite3
directly (DIP) - a future PostgresRequestRepository could substitute for
SqliteRequestRepository without any service-layer change (LSP). Interfaces are
kept narrow and specific to one entity each (ISP) rather than one god object -
notably, HistoryRepository exposes no update/delete methods at all, which is
what makes the audit trail structurally, not just conventionally, immutable.
"""
import sqlite3
from abc import ABC, abstractmethod
from typing import List, Optional

from app.models.appointment import Appointment
from app.models.appointment_request import AppointmentRequest
from app.models.appointment_request_lock import AppointmentRequestLock
from app.models.patient import Patient
from app.models.provider import Provider


class RequestRepository(ABC):
    @abstractmethod
    def create(self, conn: sqlite3.Connection, *, patient_id: int, provider_id: int,
               appointment_type: str, requested_start_at: str, duration_minutes: int,
               reason: str) -> AppointmentRequest: ...

    @abstractmethod
    def get(self, conn: sqlite3.Connection, request_id: int) -> Optional[AppointmentRequest]: ...

    @abstractmethod
    def list_for_patient(self, conn: sqlite3.Connection, patient_id: int) -> List[AppointmentRequest]: ...

    @abstractmethod
    def list_for_provider(self, conn: sqlite3.Connection, provider_id: int) -> List[AppointmentRequest]: ...

    @abstractmethod
    def update_status(self, conn: sqlite3.Connection, request_id: int, expected_version: int,
                       new_status: str) -> bool: ...

    @abstractmethod
    def list_pending_siblings(self, conn: sqlite3.Connection, provider_id: int, slot_start_at: str,
                               exclude_request_id: int) -> List[AppointmentRequest]: ...


class LockRepository(ABC):
    @abstractmethod
    def insert_locked(self, conn: sqlite3.Connection, *, request_id: int, provider_id: int,
                       slot_start_at: str) -> int:
        """Raises sqlite3.IntegrityError if the provider+slot is already locked."""

    @abstractmethod
    def release(self, conn: sqlite3.Connection, lock_id: int) -> None: ...

    @abstractmethod
    def get(self, conn: sqlite3.Connection, lock_id: int) -> Optional[AppointmentRequestLock]: ...


class AppointmentRepository(ABC):
    @abstractmethod
    def create(self, conn: sqlite3.Connection, lock_id: int) -> int: ...

    @abstractmethod
    def get(self, conn: sqlite3.Connection, appointment_id: int) -> Optional[Appointment]: ...

    @abstractmethod
    def get_by_lock(self, conn: sqlite3.Connection, lock_id: int) -> Optional[Appointment]: ...

    @abstractmethod
    def get_active_by_request(self, conn: sqlite3.Connection, request_id: int) -> Optional[Appointment]: ...

    @abstractmethod
    def repoint_lock(self, conn: sqlite3.Connection, appointment_id: int, new_lock_id: int,
                      expected_version: int) -> bool: ...

    @abstractmethod
    def soft_delete(self, conn: sqlite3.Connection, appointment_id: int, expected_version: int) -> bool: ...


class HistoryRepository(ABC):
    @abstractmethod
    def add(self, conn: sqlite3.Connection, *, appointment_request_id: int, action: str,
            actor_role: str, actor_id: Optional[int], old_value: Optional[str],
            new_value: Optional[str], metadata: Optional[dict]) -> None: ...

    @abstractmethod
    def list_for_request(self, conn: sqlite3.Connection, request_id: int) -> List[dict]: ...
    # No update() or delete(): immutability is structural, not conventional.


class NotificationRepository(ABC):
    @abstractmethod
    def add(self, conn: sqlite3.Connection, *, appointment_request_id: int, channel: str,
            recipient: str, message: str, status: str) -> None: ...

    @abstractmethod
    def list_recent(self, conn: sqlite3.Connection, limit: int = 20) -> List[dict]: ...


class UserRepository(ABC):
    @abstractmethod
    def create_patient(self, conn: sqlite3.Connection, name: str, contact: str) -> Patient: ...

    @abstractmethod
    def create_provider(self, conn: sqlite3.Connection, name: str, specialty: str, contact: str) -> Provider: ...

    @abstractmethod
    def list_patients(self, conn: sqlite3.Connection) -> List[Patient]: ...

    @abstractmethod
    def list_providers(self, conn: sqlite3.Connection) -> List[Provider]: ...

    @abstractmethod
    def get_patient(self, conn: sqlite3.Connection, patient_id: int) -> Optional[Patient]: ...

    @abstractmethod
    def get_provider(self, conn: sqlite3.Connection, provider_id: int) -> Optional[Provider]: ...
