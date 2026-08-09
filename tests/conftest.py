import pytest

import app.config as config_module
import app.db.connection as connection_module
from app.domain import events
from app.repositories.sqlite_appointment_repository import SqliteAppointmentRepository
from app.repositories.sqlite_history_repository import SqliteHistoryRepository
from app.repositories.sqlite_lock_repository import SqliteLockRepository
from app.repositories.sqlite_notification_repository import SqliteNotificationRepository
from app.repositories.sqlite_request_repository import SqliteRequestRepository
from app.repositories.sqlite_user_repository import SqliteUserRepository
from app.services import history_listener
from app.services.appointment_service import AppointmentService
from app.services.confirmation_service import ConfirmationService
from app.services.user_service import UserService

# Subscribed once for the whole test session - matches what main.py does at
# app startup. Subscribing per-test would duplicate history rows across tests
# sharing the module-level subscriber list.
events.subscribe(history_listener.on_appointment_event)


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Each test gets its own SQLite file so tests never interfere with each
    other or with a developer's real appointments.db."""
    test_settings = config_module.Settings(db_path=str(tmp_path / "test.db"))
    monkeypatch.setattr(connection_module, "settings", test_settings)
    connection_module.init_db()
    yield


@pytest.fixture
def repos():
    return {
        "request": SqliteRequestRepository(),
        "lock": SqliteLockRepository(),
        "appointment": SqliteAppointmentRepository(),
        "history": SqliteHistoryRepository(),
        "notification": SqliteNotificationRepository(),
        "user": SqliteUserRepository(),
    }


@pytest.fixture
def user_service(repos):
    return UserService(repos["user"])


@pytest.fixture
def appointment_service(repos):
    return AppointmentService(
        repos["request"], repos["lock"], repos["appointment"], repos["history"], repos["notification"]
    )


@pytest.fixture
def confirmation_service(repos):
    return ConfirmationService(repos["request"], repos["lock"], repos["appointment"], repos["history"])


@pytest.fixture
def patient(user_service):
    return user_service.create_patient("Test Patient", "patient@test.local")


@pytest.fixture
def patient2(user_service):
    return user_service.create_patient("Test Patient 2", "patient2@test.local")


@pytest.fixture
def provider(user_service):
    return user_service.create_provider("Test Provider", "General Practice", "provider@test.local")


def current_request(repos, request_id):
    conn = connection_module.get_connection()
    try:
        return repos["request"].get(conn, request_id)
    finally:
        conn.close()
