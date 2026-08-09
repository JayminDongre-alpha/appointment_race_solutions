"""Observer event bus, synchronous dispatch only.

emit_sync() is called from inside a Command's open write_transaction(), passing
the same connection along, so a subscriber (history_listener) writes its audit
row atomically with the state change it's describing. This is deliberately
NOT used for notifications (Problem 3): those must run after the transaction
has committed and after the HTTP response is sent, which the router wires up
directly via FastAPI's BackgroundTasks rather than through this bus, so a slow
or failing notification can never be on the critical path of a confirm.
"""
import sqlite3
from dataclasses import dataclass
from typing import Callable, List, Optional


@dataclass(frozen=True)
class AppointmentEvent:
    appointment_request_id: int
    action: str
    actor_role: str
    actor_id: Optional[int]
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    metadata: Optional[dict] = None


_subscribers: List[Callable[[AppointmentEvent, sqlite3.Connection], None]] = []


def subscribe(handler: Callable[[AppointmentEvent, sqlite3.Connection], None]) -> None:
    _subscribers.append(handler)


def emit_sync(event: AppointmentEvent, conn: sqlite3.Connection) -> None:
    for handler in _subscribers:
        handler(event, conn)
