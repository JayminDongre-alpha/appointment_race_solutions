"""Problem 3: scheduled by the router via BackgroundTasks only after the
confirm transaction has already committed and the response is on its way -
never inside the transaction, never awaited before responding. The
safe_execute decorator means any failure here (bad data, a raising stub,
whatever) is caught, logged to notification_log as 'failed', and never
propagates - confirm's success was already decided before this ever runs.
"""
import functools
import logging

from app.db.connection import get_connection, write_transaction
from app.repositories.sqlite_notification_repository import SqliteNotificationRepository
from app.repositories.sqlite_request_repository import SqliteRequestRepository
from app.repositories.sqlite_user_repository import SqliteUserRepository
from app.services.notification.channel_factory import get_channel

logger = logging.getLogger("notifications")

_notification_repo = SqliteNotificationRepository()
_request_repo = SqliteRequestRepository()
_user_repo = SqliteUserRepository()


def safe_execute(func):
    @functools.wraps(func)
    def wrapper(request_id: int, *args, **kwargs):
        try:
            return func(request_id, *args, **kwargs)
        except Exception:
            logger.exception("Notification failed for request %s", request_id)
            try:
                with write_transaction() as conn:
                    _notification_repo.add(
                        conn, appointment_request_id=request_id, channel="unknown",
                        recipient="unknown", message="Notification failed", status="failed",
                    )
            except Exception:
                logger.exception("Failed to even log the notification failure for request %s", request_id)
    return wrapper


@safe_execute
def notify_confirmed(request_id: int) -> None:
    conn = get_connection()
    try:
        request = _request_repo.get(conn, request_id)
        patient = _user_repo.get_patient(conn, request.patient_id)
        provider = _user_repo.get_provider(conn, request.provider_id)
    finally:
        conn.close()

    channel = get_channel("email")
    message = channel.format_message(
        provider_name=provider.name, patient_name=patient.name, start_at=request.requested_start_at
    )
    recipient = channel.recipient(patient)

    with write_transaction() as conn:
        _notification_repo.add(
            conn, appointment_request_id=request_id, channel=channel.name,
            recipient=recipient, message=message, status="logged",
        )
    logger.info("Would send %s to %s: %s", channel.name, recipient, message)
