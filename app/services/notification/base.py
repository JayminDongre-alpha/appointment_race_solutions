from abc import ABC, abstractmethod

from app.models.patient import Patient


class NotificationChannel(ABC):
    """Strategy interface: swap how a confirmation is communicated without
    touching the caller (notifier_listener doesn't know or care which channel
    it got)."""

    name: str

    @abstractmethod
    def recipient(self, patient: Patient) -> str: ...

    @abstractmethod
    def format_message(self, *, provider_name: str, patient_name: str, start_at: str) -> str: ...
