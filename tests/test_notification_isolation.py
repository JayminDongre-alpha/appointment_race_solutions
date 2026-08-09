"""Problem 3: confirming must succeed on its own even if the notification
step is slow or broken. notify_confirmed() is exercised directly here since
in production it only runs via FastAPI's BackgroundTasks, after the response
- this test proves the isolation independent of that scheduling mechanism."""
import app.services.notification.notifier_listener as notifier_module
from app.db.connection import get_connection
from tests.conftest import current_request


def _raise_boom(preference="email"):
    raise RuntimeError("simulated channel failure")


def test_confirm_succeeds_and_is_unaffected_by_a_failing_notifier(
    appointment_service, confirmation_service, repos, patient, provider, monkeypatch
):
    req = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at="2026-09-03T11:00:00", duration_minutes=30, reason="Annual checkup",
    )

    # Confirm completes and returns normally *before* any notification code runs
    # at all in production (the router schedules it after this call returns) -
    # so this alone demonstrates confirm's success never depends on it.
    result = confirmation_service.confirm(request_id=req.id, expected_version=req.version, actor_id=provider.id)
    assert result.appointment_id is not None
    assert current_request(repos, req.id).status == "confirmed"

    # Now simulate the background task running with a broken notification channel.
    monkeypatch.setattr(notifier_module, "get_channel", _raise_boom)
    notifier_module.notify_confirmed(req.id)  # must not raise

    conn = get_connection()
    try:
        rows = repos["notification"].list_recent(conn, limit=5)
    finally:
        conn.close()
    assert rows[0]["status"] == "failed"

    # The appointment itself is untouched by the notification failure.
    assert current_request(repos, req.id).status == "confirmed"


def test_successful_notification_is_logged(appointment_service, confirmation_service, repos, patient, provider):
    req = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at="2026-09-03T11:00:00", duration_minutes=30, reason="Annual checkup",
    )
    confirmation_service.confirm(request_id=req.id, expected_version=req.version, actor_id=provider.id)

    notifier_module.notify_confirmed(req.id)

    conn = get_connection()
    try:
        rows = repos["notification"].list_recent(conn, limit=5)
    finally:
        conn.close()
    assert rows[0]["status"] == "logged"
    assert rows[0]["recipient"] == patient.contact
