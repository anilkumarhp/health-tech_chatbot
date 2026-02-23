import redis
import json
import functools
from typing import Any, Optional, Callable
from app.core.config import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

def cached(ttl: int = 300, key_prefix: str = "cache"):
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Create cache key
            cache_key = f"{key_prefix}:{func.__name__}:{hash(str(args) + str(kwargs))}"
            
            try:
                # Try to get from cache
                cached_result = redis_client.get(cache_key)
                if cached_result:
                    return json.loads(cached_result)
            except Exception:
                pass
            
            # Execute function
            result = await func(*args, **kwargs)
            
            try:
                # Store in cache
                redis_client.setex(cache_key, ttl, json.dumps(result, default=str))
            except Exception:
                pass
            
            return result
        return wrapper
    return decorator