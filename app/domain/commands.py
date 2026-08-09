"""Command pattern: each mutating action is one class with one execute(). Every
command follows the same shape - load state, check it, mutate, emit a history
event in the same transaction - which is what lets Problem 2's audit trail be
one uniform mechanism instead of one-off logging calls scattered per action.
"""
import sqlite3
from dataclasses import dataclass
from typing import List, Optional

from app.domain import events
from app.domain.events import AppointmentEvent
from app.domain.exceptions import NotFoundError, SlotConflictError, StaleWriteError
from app.domain.status_states import get_state
from app.repositories.interfaces import (
    AppointmentRepository,
    HistoryRepository,
    LockRepository,
    RequestRepository,
)


def _request_or_404(request_repo: RequestRepository, conn: sqlite3.Connection, request_id: int):
    request = request_repo.get(conn, request_id)
    if request is None:
        raise NotFoundError(f"Appointment request {request_id} not found")
    return request


class CreateRequestCommand:
    def __init__(self, request_repo: RequestRepository, history_repo: HistoryRepository):
        self.request_repo = request_repo
        self.history_repo = history_repo

    def execute(self, conn: sqlite3.Connection, *, patient_id: int, provider_id: int,
                appointment_type: str, requested_start_at: str, duration_minutes: int, reason: str):
        request = self.request_repo.create(
            conn, patient_id=patient_id, provider_id=provider_id, appointment_type=appointment_type,
            requested_start_at=requested_start_at, duration_minutes=duration_minutes, reason=reason,
        )
        events.emit_sync(
            AppointmentEvent(request.id, "created", "patient", patient_id, None, "pending"), conn
        )
        return request


@dataclass
class ConfirmResult:
    request_id: int
    appointment_id: int
    auto_cancelled_request_ids: List[int]


class ConfirmCommand:
    """Problem 4's core: gated by the lock table's partial UNIQUE index, and
    auto-cancels sibling pending requests for the same provider+slot."""

    def __init__(self, request_repo: RequestRepository, lock_repo: LockRepository,
                 appointment_repo: AppointmentRepository, history_repo: HistoryRepository):
        self.request_repo = request_repo
        self.lock_repo = lock_repo
        self.appointment_repo = appointment_repo
        self.history_repo = history_repo

    def execute(self, conn: sqlite3.Connection, *, request_id: int, expected_version: int,
                actor_role: str, actor_id: int) -> ConfirmResult:
        request = _request_or_404(self.request_repo, conn, request_id)
        if request.version != expected_version:
            raise StaleWriteError(current=request.__dict__)
        get_state(request.status).assert_can_confirm()

        try:
            lock_id = self.lock_repo.insert_locked(
                conn, request_id=request.id, provider_id=request.provider_id,
                slot_start_at=request.requested_start_at,
            )
        except sqlite3.IntegrityError:
            raise SlotConflictError()

        if not self.request_repo.update_status(conn, request.id, expected_version, "confirmed"):
            # Lost a race on the request row itself between the read above and here.
            raise StaleWriteError(current=self.request_repo.get(conn, request.id).__dict__)

        appointment_id = self.appointment_repo.create(conn, lock_id)
        events.emit_sync(
            AppointmentEvent(request.id, "locked", actor_role, actor_id, "pending", "confirmed"), conn
        )

        auto_cancelled = []
        for sibling in self.request_repo.list_pending_siblings(
            conn, request.provider_id, request.requested_start_at, exclude_request_id=request.id
        ):
            if self.request_repo.update_status(conn, sibling.id, sibling.version, "cancelled"):
                auto_cancelled.append(sibling.id)
                events.emit_sync(
                    AppointmentEvent(
                        sibling.id, "auto_cancelled", "system", None, "pending", "cancelled",
                        metadata={"superseded_by_request_id": request.id},
                    ),
                    conn,
                )

        return ConfirmResult(request_id=request.id, appointment_id=appointment_id,
                              auto_cancelled_request_ids=auto_cancelled)


class RescheduleCommand:
    """Shares Problem 4's lock-uniqueness gate: moving a confirmed appointment
    to a new time must not collide with another provider's confirmed slot."""

    def __init__(self, request_repo: RequestRepository, lock_repo: LockRepository,
                 appointment_repo: AppointmentRepository, history_repo: HistoryRepository):
        self.request_repo = request_repo
        self.lock_repo = lock_repo
        self.appointment_repo = appointment_repo
        self.history_repo = history_repo

    def execute(self, conn: sqlite3.Connection, *, request_id: int, expected_version: int,
                new_start_at: str, actor_role: str, actor_id: int):
        request = _request_or_404(self.request_repo, conn, request_id)
        if request.version != expected_version:
            raise StaleWriteError(current=request.__dict__)
        get_state(request.status).assert_can_reschedule()

        appointment = self.appointment_repo.get_active_by_request(conn, request.id)
        if appointment is None:
            raise NotFoundError("No active booking to reschedule")

        old_start_at = request.requested_start_at
        try:
            new_lock_id = self.lock_repo.insert_locked(
                conn, request_id=request.id, provider_id=request.provider_id, slot_start_at=new_start_at,
            )
        except sqlite3.IntegrityError:
            raise SlotConflictError("The provider already has a confirmed appointment at that time")

        old_lock_id = appointment.lock_id
        if not self.appointment_repo.repoint_lock(conn, appointment.id, new_lock_id, appointment.version):
            raise StaleWriteError(current=appointment.__dict__)
        self.lock_repo.release(conn, old_lock_id)

        if not self.request_repo.update_status(conn, request.id, expected_version, "confirmed"):
            raise StaleWriteError(current=self.request_repo.get(conn, request.id).__dict__)
        # status stays 'confirmed' but requested_start_at needs updating too
        conn.execute(
            "UPDATE appointment_request SET requested_start_at = ? WHERE id = ?",
            (new_start_at, request.id),
        )

        events.emit_sync(
            AppointmentEvent(request.id, "rescheduled", actor_role, actor_id, old_start_at, new_start_at),
            conn,
        )
        return self.request_repo.get(conn, request.id)


class CancelCommand:
    def __init__(self, request_repo: RequestRepository, lock_repo: LockRepository,
                 appointment_repo: AppointmentRepository, history_repo: HistoryRepository):
        self.request_repo = request_repo
        self.lock_repo = lock_repo
        self.appointment_repo = appointment_repo
        self.history_repo = history_repo

    def execute(self, conn: sqlite3.Connection, *, request_id: int, expected_version: int,
                actor_role: str, actor_id: int):
        request = _request_or_404(self.request_repo, conn, request_id)
        if request.version != expected_version:
            raise StaleWriteError(current=request.__dict__)
        get_state(request.status).assert_can_cancel()

        appointment = self.appointment_repo.get_active_by_request(conn, request.id)
        if appointment is not None:
            if not self.appointment_repo.soft_delete(conn, appointment.id, appointment.version):
                raise StaleWriteError(current=appointment.__dict__)
            self.lock_repo.release(conn, appointment.lock_id)

        if not self.request_repo.update_status(conn, request.id, expected_version, "cancelled"):
            raise StaleWriteError(current=self.request_repo.get(conn, request.id).__dict__)

        events.emit_sync(
            AppointmentEvent(request.id, "cancelled", actor_role, actor_id, "confirmed", "cancelled"), conn
        )
        return self.request_repo.get(conn, request.id)
