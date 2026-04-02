# backend/app/services/cache_service.py

import json
from typing import Any, Optional

from app.db.redis_client import get_redis_client
from app.core.constants import CACHE_TTL
from app.core.logger import get_logger

logger = get_logger("cache-service")

redis_client = get_redis_client()


def get_cache(key: str) -> Optional[Any]:
    """
    Fetch cached value safely.
    Returns parsed JSON if available.
    """

    if not redis_client:
        return None

    try:
        data = redis_client.get(key)

        if data:
            return json.loads(data)

        return None

    except Exception as e:
        logger.error(f"Cache GET error for key={key}: {str(e)}")
        return None


def set_cache(key: str, value: Any) -> None:
    """
    Store value in cache with TTL.
    Automatically serializes to JSON.
    """

    if not redis_client:
        return

    try:
        serialized = json.dumps(value)
        redis_client.setex(key, CACHE_TTL, serialized)

    except Exception as e:
        logger.error(f"Cache SET error for key={key}: {str(e)}")