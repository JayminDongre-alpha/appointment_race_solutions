"""Problem 1: a provider reschedules a confirmed appointment while a patient,
still looking at the pre-reschedule state, tries to cancel it. The cancel must
be rejected against the current truth, not silently applied to stale data."""
import pytest

from app.domain.exceptions import StaleWriteError
from tests.conftest import current_request


def test_stale_cancel_after_reschedule_is_rejected(appointment_service, confirmation_service, repos, patient, provider):
    req = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at="2026-09-01T10:00:00", duration_minutes=30, reason="Annual checkup",
    )
    confirmation_service.confirm(request_id=req.id, expected_version=req.version, actor_id=provider.id)

    # This is what the patient's screen holds: the state as of right after confirm.
    patient_view = current_request(repos, req.id)

    # Provider reschedules 10:00 -> 16:00, using the *current* version (correct at this instant).
    confirmation_service.reschedule(
        request_id=req.id, expected_version=patient_view.version,
        new_start_at="2026-09-01T16:00:00", actor_id=provider.id,
    )

    # Patient, unaware of the reschedule, tries to cancel using the version they last saw.
    with pytest.raises(StaleWriteError) as exc_info:
        appointment_service.cancel(request_id=req.id, expected_version=patient_view.version, actor_id=patient.id)

    current = exc_info.value.current
    assert current["status"] == "confirmed"
    assert current["requested_start_at"] == "2026-09-01T16:00:00"

    # Nothing was silently applied: the cancel never took effect.
    final = current_request(repos, req.id)
    assert final.status == "confirmed"
    assert final.requested_start_at == "2026-09-01T16:00:00"

    # The rejected attempt itself is answerable later (Problem 2).
    history_actions = [h["action"] for h in appointment_service.get_history(req.id)]
    assert "reject_stale_write" in history_actions


def test_confirm_succeeds_when_version_matches(appointment_service, confirmation_service, patient, provider):
    req = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at="2026-09-01T10:00:00", duration_minutes=30, reason="Annual checkup",
    )
    result = confirmation_service.confirm(request_id=req.id, expected_version=req.version, actor_id=provider.id)
    assert result.appointment_id is not None
