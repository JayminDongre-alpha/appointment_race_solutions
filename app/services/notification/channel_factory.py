from app.services.notification.base import NotificationChannel
from app.services.notification.email_channel import EmailChannel
from app.services.notification.sms_channel import SmsChannel

_CHANNELS = {"email": EmailChannel(), "sms": SmsChannel()}


def get_channel(preference: str = "email") -> NotificationChannel:
    return _CHANNELS.get(preference, _CHANNELS["email"])
