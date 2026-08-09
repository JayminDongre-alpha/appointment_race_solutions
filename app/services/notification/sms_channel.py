from app.models.patient import Patient
from app.services.notification.base import NotificationChannel


class SmsChannel(NotificationChannel):
    name = "sms"

    def recipient(self, patient: Patient) -> str:
        return patient.contact

    def format_message(self, *, provider_name: str, patient_name: str, start_at: str) -> str:
        return f"Confirmed: {provider_name} on {start_at}. Reply STOP to opt out."
