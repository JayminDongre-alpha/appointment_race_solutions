from app.models.patient import Patient
from app.services.notification.base import NotificationChannel


class EmailChannel(NotificationChannel):
    name = "email"

    def recipient(self, patient: Patient) -> str:
        return patient.contact

    def format_message(self, *, provider_name: str, patient_name: str, start_at: str) -> str:
        return (
            f"Hi {patient_name}, your appointment with {provider_name} on {start_at} "
            f"has been confirmed."
        )
