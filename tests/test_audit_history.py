"""Problem 2: create -> confirm -> reschedule -> cancel must leave a complete,
ordered, never-erased trail answering when/who/what-before for every step."""
from tests.conftest import current_request


def test_full_lifecycle_recorded_in_order(appointment_service, confirmation_service, repos, patient, provider):
    req = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at="2026-09-02T09:00:00", duration_minutes=30, reason="Annual checkup",
    )
    confirmation_service.confirm(request_id=req.id, expected_version=req.version, actor_id=provider.id)

    after_confirm = current_request(repos, req.id)
    confirmation_service.reschedule(
        request_id=req.id, expected_version=after_confirm.version,
        new_start_at="2026-09-02T15:00:00", actor_id=provider.id,
    )

    after_reschedule = current_request(repos, req.id)
    appointment_service.cancel(request_id=req.id, expected_version=after_reschedule.version, actor_id=patient.id)

    history = appointment_service.get_history(req.id)
    actions = [h["action"] for h in history]
    assert actions == ["created", "locked", "rescheduled", "cancelled"]

    rescheduled = history[actions.index("rescheduled")]
    assert rescheduled["old_value"] == "2026-09-02T09:00:00"
    assert rescheduled["new_value"] == "2026-09-02T15:00:00"
    assert rescheduled["actor_role"] == "provider"

    cancelled = history[actions.index("cancelled")]
    assert cancelled["actor_role"] == "patient"
    assert cancelled["old_value"] == "confirmed"
    assert cancelled["new_value"] == "cancelled"


def test_auto_cancelled_sibling_records_who_superseded_it(appointment_service, confirmation_service, patient, patient2, provider):
    slot = "2026-09-05T10:00:00"
    winner = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=slot, duration_minutes=30, reason="A",
    )
    loser = appointment_service.create_request(
        patient_id=patient2.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=slot, duration_minutes=30, reason="B",
    )
    confirmation_service.confirm(request_id=winner.id, expected_version=winner.version, actor_id=provider.id)

    loser_history = appointment_service.get_history(loser.id)
    auto_cancelled = next(h for h in loser_history if h["action"] == "auto_cancelled")
    assert auto_cancelled["metadata"]["superseded_by_request_id"] == winner.id
