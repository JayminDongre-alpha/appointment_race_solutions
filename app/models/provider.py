from dataclasses import dataclass


@dataclass
class Provider:
    id: int
    name: str
    specialty: str
    contact: str
    created_at: str

    @classmethod
    def from_row(cls, row) -> "Provider":
        return cls(
            id=row["id"],
            name=row["name"],
            specialty=row["specialty"],
            contact=row["contact"],
            created_at=row["created_at"],
        )
