"""Problem 4: two pending requests for the same provider+slot, confirmed at
nearly the same instant, must never both end up confirmed. threading.Barrier
synchronizes the two attempts to start as close to simultaneously as possible;
each thread opens its own SQLite connection (via get_connection() inside the
service call), so this exercises real cross-connection serialization, not
just single-threaded logic."""
import threading

from app.db.connection import get_connection
from app.domain.exceptions import SlotConflictError, StaleWriteError
from tests.conftest import current_request


def test_two_simultaneous_confirms_only_one_wins(appointment_service, confirmation_service, patient, patient2, provider):
    slot = "2026-09-04T13:00:00"
    req_a = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=slot, duration_minutes=30, reason="A",
    )
    req_b = appointment_service.create_request(
        patient_id=patient2.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=slot, duration_minutes=30, reason="B",
    )

    barrier = threading.Barrier(2)
    outcomes = {}

    def attempt(label, request_id, version):
        barrier.wait()
        try:
            result = confirmation_service.confirm(request_id=request_id, expected_version=version, actor_id=provider.id)
            outcomes[label] = ("ok", result)
        except (SlotConflictError, StaleWriteError) as exc:
            outcomes[label] = ("rejected", exc)

    t1 = threading.Thread(target=attempt, args=("A", req_a.id, req_a.version))
    t2 = threading.Thread(target=attempt, args=("B", req_b.id, req_b.version))
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)

    statuses = [outcomes["A"][0], outcomes["B"][0]]
    assert statuses.count("ok") == 1, f"expected exactly one winner, got {outcomes}"
    assert statuses.count("rejected") == 1, f"expected exactly one rejection, got {outcomes}"

    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT a.id FROM appointment a
               JOIN appointment_request_lock l ON l.id = a.lock_id
               WHERE l.provider_id = ? AND l.slot_start_at = ? AND a.is_deleted = 0""",
            (provider.id, slot),
        ).fetchall()
    finally:
        conn.close()
    assert len(rows) == 1, "exactly one non-deleted appointment should exist for this provider+slot"


def test_sequential_confirm_then_reschedule_into_occupied_slot_is_rejected(
    appointment_service, confirmation_service, repos, patient, patient2, provider
):
    """Not just simultaneous confirms - a reschedule that would collide with an
    already-confirmed appointment for the same provider must also be blocked."""
    occupied_slot = "2026-09-06T09:00:00"
    other_slot = "2026-09-06T11:00:00"

    occupying = appointment_service.create_request(
        patient_id=patient.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=occupied_slot, duration_minutes=30, reason="occupying",
    )
    confirmation_service.confirm(request_id=occupying.id, expected_version=occupying.version, actor_id=provider.id)

    movable = appointment_service.create_request(
        patient_id=patient2.id, provider_id=provider.id, appointment_type="Checkup",
        requested_start_at=other_slot, duration_minutes=30, reason="movable",
    )
    confirmation_service.confirm(request_id=movable.id, expected_version=movable.version, actor_id=provider.id)
    movable_current = current_request(repos, movable.id)

    try:
        confirmation_service.reschedule(
            request_id=movable.id, expected_version=movable_current.version,
            new_start_at=occupied_slot, actor_id=provider.id,
        )
        assert False, "reschedule into an already-confirmed slot should have been rejected"
    except SlotConflictError:
        pass
