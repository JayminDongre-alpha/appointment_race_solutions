"""FastAPI DI providers - wires concrete sqlite repositories behind the
abstract interfaces (DIP). Routers depend only on these functions, never on
repository classes or sqlite3 directly.
"""
from functools import lru_cache

from app.repositories.sqlite_appointment_repository import SqliteAppointmentRepository
from app.repositories.sqlite_history_repository import SqliteHistoryRepository
from app.repositories.sqlite_lock_repository import SqliteLockRepository
from app.repositories.sqlite_notification_repository import SqliteNotificationRepository
from app.repositories.sqlite_request_repository import SqliteRequestRepository
from app.repositories.sqlite_user_repository import SqliteUserRepository
from app.services.appointment_service import AppointmentService
from app.services.confirmation_service import ConfirmationService
from app.services.user_service import UserService


@lru_cache
def get_request_repo() -> SqliteRequestRepository:
    return SqliteRequestRepository()


@lru_cache
def get_lock_repo() -> SqliteLockRepository:
    return SqliteLockRepository()


@lru_cache
def get_appointment_repo() -> SqliteAppointmentRepository:
    return SqliteAppointmentRepository()


@lru_cache
def get_history_repo() -> SqliteHistoryRepository:
    return SqliteHistoryRepository()


@lru_cache
def get_notification_repo() -> SqliteNotificationRepository:
    return SqliteNotificationRepository()


@lru_cache
def get_user_repo() -> SqliteUserRepository:
    return SqliteUserRepository()


def get_appointment_service() -> AppointmentService:
    return AppointmentService(
        get_request_repo(), get_lock_repo(), get_appointment_repo(),
        get_history_repo(), get_notification_repo(),
    )


def get_confirmation_service() -> ConfirmationService:
    return ConfirmationService(get_request_repo(), get_lock_repo(), get_appointment_repo(), get_history_repo())


def get_user_service() -> UserService:
    return UserService(get_user_repo())
