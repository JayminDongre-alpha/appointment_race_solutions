from typing import List

from app.db.connection import get_connection, write_transaction
from app.db.redis_client import cache_get, cache_invalidate, cache_set
from app.domain.commands import CancelCommand, CreateRequestCommand
from app.domain.exceptions import NotFoundError, StaleWriteError
from app.repositories.interfaces import (
    AppointmentRepository,
    HistoryRepository,
    LockRepository,
    NotificationRepository,
    RequestRepository,
)
from app.services._conflict_logging import log_stale_write_rejection


def _cache_key(role: str, user_id: int) -> str:
    return f"appointments:{role}:{user_id}"


_LIST_SQL = """
    SELECT
        r.id AS id, r.appointment_type AS appointment_type, r.reason AS reason,
        r.status AS status, r.version AS version, r.requested_start_at AS requested_start_at,
        p.id AS patient_id, p.name AS patient_name,
        pr.id AS provider_id, pr.name AS provider_name,
        COALESCE(l.slot_start_at, r.requested_start_at) AS start_at
    FROM appointment_request r
    JOIN patient p ON p.id = r.patient_id
    JOIN provider pr ON pr.id = r.provider_id
    LEFT JOIN appointment a ON a.id = (
        SELECT a2.id FROM appointment a2
        JOIN appointment_request_lock l2 ON l2.id = a2.lock_id
        WHERE l2.appointment_request_id = r.id AND a2.is_deleted = 0
        ORDER BY a2.id DESC LIMIT 1
    )
    LEFT JOIN appointment_request_lock l ON l.id = a.lock_id
    WHERE {filter}
    ORDER BY start_at
"""


class AppointmentService:
    """Facade: routers only ever talk to this (and ConfirmationService), never
    to repositories or Commands directly."""

    def __init__(self, request_repo: RequestRepository, lock_repo: LockRepository,
                 appointment_repo: AppointmentRepository, history_repo: HistoryRepository,
                 notification_repo: NotificationRepository):
        self.request_repo = request_repo
        self.lock_repo = lock_repo
        self.appointment_repo = appointment_repo
        self.history_repo = history_repo
        self.notification_repo = notification_repo

    def create_request(self, *, patient_id: int, provider_id: int, appointment_type: str,
                        requested_start_at: str, duration_minutes: int, reason: str):
        with write_transaction() as conn:
            request = CreateRequestCommand(self.request_repo, self.history_repo).execute(
                conn, patient_id=patient_id, provider_id=provider_id, appointment_type=appointment_type,
                requested_start_at=requested_start_at, duration_minutes=duration_minutes, reason=reason,
            )
        cache_invalidate(_cache_key("patient", patient_id), _cache_key("provider", provider_id))
        return request

    def cancel(self, *, request_id: int, expected_version: int, actor_id: int):
        request = self._peek(request_id)
        try:
            with write_transaction() as conn:
                return CancelCommand(
                    self.request_repo, self.lock_repo, self.appointment_repo, self.history_repo
                ).execute(conn, request_id=request_id, expected_version=expected_version,
                          actor_role="patient", actor_id=actor_id)
        except StaleWriteError as e:
            log_stale_write_rejection(
                request_id=request_id, expected_version=expected_version,
                current_version=e.current.get("version"), actor_role="patient",
                actor_id=actor_id, action_attempted="cancel",
            )
            raise
        finally:
            cache_invalidate(_cache_key("patient", request.patient_id), _cache_key("provider", request.provider_id))

    def list_for_patient(self, patient_id: int) -> List[dict]:
        key = _cache_key("patient", patient_id)
        cached = cache_get(key)
        if cached is not None:
            return cached
        conn = get_connection()
        try:
            rows = conn.execute(_LIST_SQL.format(filter="r.patient_id = ?"), (patient_id,)).fetchall()
            result = [dict(r) for r in rows]
        finally:
            conn.close()
        cache_set(key, result)
        return result

    def list_for_provider(self, provider_id: int) -> List[dict]:
        key = _cache_key("provider", provider_id)
        cached = cache_get(key)
        if cached is not None:
            return cached
        conn = get_connection()
        try:
            rows = conn.execute(_LIST_SQL.format(filter="r.provider_id = ?"), (provider_id,)).fetchall()
            result = [dict(r) for r in rows]
        finally:
            conn.close()
        cache_set(key, result)
        return result

    def get_history(self, request_id: int) -> List[dict]:
        conn = get_connection()
        try:
            return self.history_repo.list_for_request(conn, request_id)
        finally:
            conn.close()

    def get_recent_notifications(self, limit: int = 20) -> List[dict]:
        conn = get_connection()
        try:
            return self.notification_repo.list_recent(conn, limit)
        finally:
            conn.close()

    def _peek(self, request_id: int):
        conn = get_connection()
        try:
            request = self.request_repo.get(conn, request_id)
        finally:
            conn.close()
        if request is None:
            raise NotFoundError(f"Appointment request {request_id} not found")
        return request
