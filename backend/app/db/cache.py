# backend/app/db/cache.py

import json
from app.db.redis_client import get_redis_client
from app.core.constants import CACHE_TTL

redis_client = None


async def initialize_cache():
    """
    Initialize Redis connection (async-safe)
    """
    global redis_client
    redis_client = get_redis_client()


def set_cache(key: str, value):
    if redis_client:
        try:
            redis_client.setex(key, CACHE_TTL, json.dumps(value))
        except Exception:
            pass


def get_cache(key: str):
    if redis_client:
        try:
            data = redis_client.get(key)
            if data:
                return json.loads(data)
        except Exception:
            pass

    return None