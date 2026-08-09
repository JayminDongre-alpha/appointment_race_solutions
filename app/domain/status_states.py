"""State pattern for appointment_request.status transitions.

Keeps "what's allowed from this status" in one place per status, instead of
if/else chains scattered across services. Adding a new status or transition
rule means adding/editing one state class (OCP), not hunting through the
codebase for every place status is checked.
"""
from app.domain.exceptions import InvalidStateError


class RequestState:
    name: str

    def assert_can_confirm(self) -> None:
        raise InvalidStateError(f"Cannot confirm a request in '{self.name}' status")

    def assert_can_cancel(self) -> None:
        raise InvalidStateError(f"Cannot cancel a request in '{self.name}' status")

    def assert_can_reschedule(self) -> None:
        raise InvalidStateError(f"Cannot reschedule a request in '{self.name}' status")


class PendingState(RequestState):
    name = "pending"

    def assert_can_confirm(self) -> None:
        pass  # allowed


class ConfirmedState(RequestState):
    name = "confirmed"

    def assert_can_cancel(self) -> None:
        pass  # allowed

    def assert_can_reschedule(self) -> None:
        pass  # allowed


class CancelledState(RequestState):
    name = "cancelled"
    # terminal state: nothing is allowed, base class defaults all apply


_STATES = {
    "pending": PendingState(),
    "confirmed": ConfirmedState(),
    "cancelled": CancelledState(),
}


def get_state(status: str) -> RequestState:
    return _STATES[status]
