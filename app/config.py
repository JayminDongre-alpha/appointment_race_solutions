import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_path: str = os.environ.get("APPOINTMENTS_DB_PATH", "appointments.db")
    redis_url: str = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    cache_ttl_seconds: int = int(os.environ.get("CACHE_TTL_SECONDS", "30"))
    busy_timeout_ms: int = int(os.environ.get("SQLITE_BUSY_TIMEOUT_MS", "5000"))


settings = Settings()
