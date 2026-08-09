from dataclasses import dataclass


@dataclass
class AppointmentRequestLock:
    id: int
    appointment_request_id: int
    provider_id: int
    slot_start_at: str
    status: str
    created_at: str

    @classmethod
    def from_row(cls, row) -> "AppointmentRequestLock":
        return cls(
            id=row["id"],
            appointment_request_id=row["appointment_request_id"],
            provider_id=row["provider_id"],
            slot_start_at=row["slot_start_at"],
            status=row["status"],
            created_at=row["created_at"],
        )
