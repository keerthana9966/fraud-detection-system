"""Redis client for caching and pub/sub."""
import json
from typing import Any, Optional
import redis.asyncio as aioredis
import structlog

from app.core.config import settings

logger = structlog.get_logger()


class RedisClient:
    def __init__(self):
        self.client: Optional[aioredis.Redis] = None

    async def connect(self):
        self.client = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
        await self.client.ping()
        logger.info("Redis connection established")

    async def disconnect(self):
        if self.client:
            await self.client.close()

    async def get(self, key: str) -> Optional[Any]:
        try:
            value = await self.client.get(key)
            return json.loads(value) if value else None
        except Exception as e:
            logger.warning("redis_get_failed", key=key, error=str(e))
            return None

    async def set(self, key: str, value: Any, ttl: int = settings.REDIS_CACHE_TTL):
        try:
            await self.client.setex(key, ttl, json.dumps(value, default=str))
        except Exception as e:
            logger.warning("redis_set_failed", key=key, error=str(e))

    async def delete(self, key: str):
        try:
            await self.client.delete(key)
        except Exception as e:
            logger.warning("redis_delete_failed", key=key, error=str(e))

    async def increment(self, key: str, ttl: int = 3600) -> int:
        """Atomic increment for rate limiting / velocity tracking."""
        pipe = self.client.pipeline()
        await pipe.incr(key)
        await pipe.expire(key, ttl)
        results = await pipe.execute()
        return results[0]

    async def get_velocity(self, customer_id: str, window: str) -> int:
        """Get transaction velocity for a customer in a time window."""
        key = f"velocity:{customer_id}:{window}"
        value = await self.client.get(key)
        return int(value) if value else 0

    async def increment_velocity(self, customer_id: str, window: str, ttl: int):
        key = f"velocity:{customer_id}:{window}"
        return await self.increment(key, ttl)

    async def publish(self, channel: str, message: dict):
        """Publish a message to a Redis channel."""
        try:
            await self.client.publish(channel, json.dumps(message, default=str))
        except Exception as e:
            logger.warning("redis_publish_failed", channel=channel, error=str(e))

    async def cache_user_profile(self, customer_id: str, profile: dict):
        await self.set(f"profile:{customer_id}", profile, ttl=300)

    async def get_user_profile_cache(self, customer_id: str) -> Optional[dict]:
        return await self.get(f"profile:{customer_id}")


redis_client = RedisClient()
