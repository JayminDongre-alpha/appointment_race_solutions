from app.db.connection import get_connection, write_transaction
from app.db.redis_client import cache_invalidate
from app.domain.commands import ConfirmCommand, RescheduleCommand
from app.domain.exceptions import NotFoundError, SlotConflictError, StaleWriteError
from app.repositories.interfaces import AppointmentRepository, HistoryRepository, LockRepository, RequestRepository
from app.services._conflict_logging import log_stale_write_rejection
from app.services.appointment_service import _cache_key


class ConfirmationService:
    """Problem 4 + the reschedule half of Problem 1 live here: both mutations
    touch the lock table's uniqueness guarantee, so they're grouped together
    rather than split across two unrelated services."""

    def __init__(self, request_repo: RequestRepository, lock_repo: LockRepository,
                 appointment_repo: AppointmentRepository, history_repo: HistoryRepository):
        self.request_repo = request_repo
        self.lock_repo = lock_repo
        self.appointment_repo = appointment_repo
        self.history_repo = history_repo

    def confirm(self, *, request_id: int, expected_version: int, actor_id: int):
        request = self._peek(request_id)
        try:
            with write_transaction() as conn:
                result = ConfirmCommand(
                    self.request_repo, self.lock_repo, self.appointment_repo, self.history_repo
                ).execute(conn, request_id=request_id, expected_version=expected_version,
                          actor_role="provider", actor_id=actor_id)
        except StaleWriteError as e:
            log_stale_write_rejection(
                request_id=request_id, expected_version=expected_version,
                current_version=e.current.get("version"), actor_role="provider",
                actor_id=actor_id, action_attempted="confirm",
            )
            cache_invalidate(_cache_key("patient", request.patient_id), _cache_key("provider", request.provider_id))
            raise
        except SlotConflictError:
            cache_invalidate(_cache_key("provider", request.provider_id))
            raise
        else:
            keys = {_cache_key("patient", request.patient_id), _cache_key("provider", request.provider_id)}
            for sibling_id in result.auto_cancelled_request_ids:
                sibling = self._peek(sibling_id)
                keys.add(_cache_key("patient", sibling.patient_id))
            cache_invalidate(*keys)
            return result

    def reschedule(self, *, request_id: int, expected_version: int, new_start_at: str, actor_id: int):
        request = self._peek(request_id)
        try:
            with write_transaction() as conn:
                updated = RescheduleCommand(
                    self.request_repo, self.lock_repo, self.appointment_repo, self.history_repo
                ).execute(conn, request_id=request_id, expected_version=expected_version,
                          new_start_at=new_start_at, actor_role="provider", actor_id=actor_id)
        except StaleWriteError as e:
            log_stale_write_rejection(
                request_id=request_id, expected_version=expected_version,
                current_version=e.current.get("version"), actor_role="provider",
                actor_id=actor_id, action_attempted="reschedule",
            )
            cache_invalidate(_cache_key("patient", request.patient_id), _cache_key("provider", request.provider_id))
            raise
        except SlotConflictError:
            cache_invalidate(_cache_key("provider", request.provider_id))
            raise
        else:
            cache_invalidate(_cache_key("patient", request.patient_id), _cache_key("provider", request.provider_id))
            return updated

    def _peek(self, request_id: int):
        conn = get_connection()
        try:
            request = self.request_repo.get(conn, request_id)
        finally:
            conn.close()
        if request is None:
            raise NotFoundError(f"Appointment request {request_id} not found")
        return request
