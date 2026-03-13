"""
Redis cache service for real-time metrics and pub/sub.
"""
import json
import os
from typing import Any, Dict, Optional

import redis.asyncio as aioredis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

_redis: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis


async def cache_set(key: str, value: Any, ttl: int = 300) -> None:
    r = await get_redis()
    await r.setex(key, ttl, json.dumps(value, default=str))


async def cache_get(key: str) -> Optional[Any]:
    r = await get_redis()
    raw = await r.get(key)
    if raw:
        return json.loads(raw)
    return None


async def cache_delete(key: str) -> None:
    r = await get_redis()
    await r.delete(key)


async def publish_event(channel: str, data: Dict[str, Any]) -> None:
    """Publish an event to a Redis pub/sub channel for SSE streaming."""
    r = await get_redis()
    await r.publish(channel, json.dumps(data, default=str))


async def close_redis() -> None:
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None
