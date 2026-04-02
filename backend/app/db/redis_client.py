# backend/app/db/redis_client.py

import redis
from app.core.config import settings

_redis_client = None


def get_redis_client():
    global _redis_client

    if _redis_client is None:
        try:
            _redis_client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True
            )
        except Exception as e:
            print(f"Redis connection failed: {e}")
            _redis_client = None

    return _redis_client