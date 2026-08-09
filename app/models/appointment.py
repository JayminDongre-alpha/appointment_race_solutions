from dataclasses import dataclass


@dataclass
class Appointment:
    id: int
    lock_id: int
    is_deleted: bool
    version: int
    created_at: str
    updated_at: str

    @classmethod
    def from_row(cls, row) -> "Appointment":
        return cls(
            id=row["id"],
            lock_id=row["lock_id"],
            is_deleted=bool(row["is_deleted"]),
            version=row["version"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
