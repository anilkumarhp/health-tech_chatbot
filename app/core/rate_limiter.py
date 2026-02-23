import time
import redis
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict, Optional
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

class RateLimiter:
    def __init__(self, redis_url: str = None):
        self.redis_client = redis.from_url(redis_url or settings.REDIS_URL, decode_responses=True)
        
    def is_allowed(self, key: str, limit: int, window: int) -> tuple[bool, Dict[str, int]]:
        """Check if request is allowed based on rate limit."""
        try:
            current_time = int(time.time())
            pipe = self.redis_client.pipeline()
            
            # Remove expired entries
            pipe.zremrangebyscore(key, 0, current_time - window)
            
            # Count current requests
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(current_time): current_time})
            
            # Set expiry
            pipe.expire(key, window)
            
            results = pipe.execute()
            request_count = results[1]
            
            remaining = max(0, limit - request_count)
            reset_time = current_time + window
            
            return request_count < limit, {
                "limit": limit,
                "remaining": remaining,
                "reset": reset_time,
                "retry_after": window if request_count >= limit else 0
            }
        except Exception as e:
            logger.error(f"Rate limiting error: {e}")
            # Allow request if Redis fails
            return True, {"limit": limit, "remaining": limit, "reset": int(time.time()) + window}

# Global rate limiter instance
rate_limiter = RateLimiter()

async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware."""
    # Skip rate limiting for health checks
    if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
        return await call_next(request)
    
    # Get client IP
    client_ip = request.client.host
    if "x-forwarded-for" in request.headers:
        client_ip = request.headers["x-forwarded-for"].split(",")[0].strip()
    
    # Different limits for different endpoints
    if request.url.path.startswith("/api/v1/chat"):
        limit, window = 20, 60  # 20 requests per minute for chat
    else:
        limit, window = 100, 60  # 100 requests per minute for other endpoints
    
    key = f"rate_limit:{client_ip}:{request.url.path}"
    allowed, info = rate_limiter.is_allowed(key, limit, window)
    
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={
                "error": "Rate limit exceeded",
                "message": f"Too many requests. Limit: {limit} per {window} seconds",
                "retry_after": info["retry_after"]
            },
            headers={
                "X-RateLimit-Limit": str(info["limit"]),
                "X-RateLimit-Remaining": str(info["remaining"]),
                "X-RateLimit-Reset": str(info["reset"]),
                "Retry-After": str(info["retry_after"])
            }
        )
    
    response = await call_next(request)
    
    # Add rate limit headers to response
    response.headers["X-RateLimit-Limit"] = str(info["limit"])
    response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
    response.headers["X-RateLimit-Reset"] = str(info["reset"])
    
    return response