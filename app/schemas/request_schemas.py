from typing import Optional

from pydantic import BaseModel


class CreateRequestIn(BaseModel):
    patient_id: int
    provider_id: int
    appointment_type: str
    requested_start_at: str
    duration_minutes: int = 30
    reason: Optional[str] = None


class CancelIn(BaseModel):
    expected_version: int
    actor_id: int


class ConfirmIn(BaseModel):
    expected_version: int
    actor_id: int


class RescheduleIn(BaseModel):
    expected_version: int
    new_start_at: str
    actor_id: int
