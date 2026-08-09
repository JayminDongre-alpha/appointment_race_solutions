"""Shared by every service method that can raise StaleWriteError: logs the
rejected attempt to appointment_history in its OWN transaction, separate from
the failed command's transaction (which was already rolled back - a history
row written inside a rolled-back transaction would vanish with it). This is
what lets Problem 1's "reject_stale_write" entries survive to answer later
questions like Problem 2's "was anything attempted here that didn't stick."
"""
from app.db.connection import write_transaction
from app.repositories.sqlite_history_repository import SqliteHistoryRepository

_history_repo = SqliteHistoryRepository()


def log_stale_write_rejection(*, request_id: int, expected_version: int, current_version,
                               actor_role: str, actor_id: int, action_attempted: str) -> None:
    with write_transaction() as conn:
        _history_repo.add(
            conn,
            appointment_request_id=request_id,
            action="reject_stale_write",
            actor_role=actor_role,
            actor_id=actor_id,
            old_value=str(expected_version),
            new_value=str(current_version),
            metadata={"action_attempted": action_attempted},
        )
