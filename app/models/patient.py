from dataclasses import dataclass


@dataclass
class Patient:
    id: int
    name: str
    contact: str
    created_at: str

    @classmethod
    def from_row(cls, row) -> "Patient":
        return cls(
            id=row["id"],
            name=row["name"],
            contact=row["contact"],
            created_at=row["created_at"],
        )
