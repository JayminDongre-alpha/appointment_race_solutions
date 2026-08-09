from typing import Optional

from pydantic import BaseModel


class AppointmentOut(BaseModel):
    id: int
    status: str
    version: int
    appointment_type: str
    reason: Optional[str] = None
    start_at: str
    patient_id: int
    patient_name: str
    provider_id: int
    provider_name: str


class UserOut(BaseModel):
    id: int
    name: str
    contact: Optional[str] = None
