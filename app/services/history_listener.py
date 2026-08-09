"""Observer subscriber: reacts to every AppointmentEvent by writing one
appointment_history row, using the SAME connection/transaction the event was
emitted from - so the audit entry is atomic with the state change it
describes, never eventually-consistent or losable to a later crash.
"""
from app.domain.events import AppointmentEvent
from app.repositories.sqlite_history_repository import SqliteHistoryRepository

_history_repo = SqliteHistoryRepository()


def on_appointment_event(event: AppointmentEvent, conn) -> None:
    _history_repo.add(
        conn,
        appointment_request_id=event.appointment_request_id,
        action=event.action,
        actor_role=event.actor_role,
        actor_id=event.actor_id,
        old_value=event.old_value,
        new_value=event.new_value,
        metadata=event.metadata,
    )
