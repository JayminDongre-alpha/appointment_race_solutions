"""Singleton Redis client for caching appointment-list reads.

Redis is used for exactly one job here: caching read-heavy list queries,
invalidated on any write that touches the affected patient/provider. It is
deliberately not used for locking or queueing (Problem 4's lock lives in
SQLite; Problem 3's notification is a FastAPI BackgroundTask) — each concern
sits at the layer best suited to guarantee it, not wherever a piece of
infrastructure happens to be available. If Redis is unreachable, caching is
skipped silently; it's a performance backstop, not a correctness dependency.
"""
import json
from typing import Any, Optional

import redis

from app.config import settings

_client: Optional["redis.Redis"] = None
_unavailable = False


def get_client() -> Optional["redis.Redis"]:
    global _client, _unavailable
    if _unavailable:
        return None
    if _client is None:
        try:
            _client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.2)
            _client.ping()
        except redis.RedisError:
            _unavailable = True
            _client = None
    return _client


def cache_get(key: str) -> Optional[Any]:
    client = get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        return json.loads(raw) if raw else None
    except redis.RedisError:
        return None


def cache_set(key: str, value: Any, ttl_seconds: int = None) -> None:
    client = get_client()
    if client is None:
        return
    try:
        client.setex(key, ttl_seconds or settings.cache_ttl_seconds, json.dumps(value))
    except redis.RedisError:
        pass


def cache_invalidate(*keys: str) -> None:
    client = get_client()
    if client is None or not keys:
        return
    try:
        client.delete(*keys)
    except redis.RedisError:
        pass
