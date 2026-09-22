"""Redis cache wrapper."""
import json
import redis.asyncio as redis
from app.core.config import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


async def get_cache(key: str) -> dict | None:
    """Get value from cache."""
    data = await redis_client.get(key)
    return json.loads(data) if data else None


async def set_cache(key: str, value: dict, ttl: int = 3600) -> None:
    """Set value in cache with TTL."""
    await redis_client.set(key, json.dumps(value), ex=ttl)


async def delete_cache(key: str) -> None:
    """Delete value from cache."""
    await redis_client.delete(key)


async def clear_pattern(pattern: str) -> None:
    """Clear all keys matching pattern."""
    keys = await redis_client.keys(pattern)
    if keys:
        await redis_client.delete(*keys)
