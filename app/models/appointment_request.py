from dataclasses import dataclass


@dataclass
class AppointmentRequest:
    id: int
    patient_id: int
    provider_id: int
    appointment_type: str
    requested_start_at: str
    duration_minutes: int
    reason: str
    status: str
    version: int
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row) -> "AppointmentRequest":
        return cls(
            id=row["id"],
            patient_id=row["patient_id"],
            provider_id=row["provider_id"],
            appointment_type=row["appointment_type"],
            requested_start_at=row["requested_start_at"],
            duration_minutes=row["duration_minutes"],
            reason=row["reason"],
            status=row["status"],
            version=row["version"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
