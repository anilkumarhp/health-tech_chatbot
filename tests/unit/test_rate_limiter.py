import pytest
import asyncio
import time
from unittest.mock import Mock, patch, AsyncMock
from app.core.rate_limiter import RateLimiter, rate_limit_middleware
from fastapi import Request
from fastapi.responses import JSONResponse

class TestRateLimiter:
    
    @pytest.fixture
    def mock_redis(self):
        """Mock Redis client."""
        mock_redis = Mock()
        mock_redis.pipeline.return_value = mock_redis
        mock_redis.zremrangebyscore.return_value = mock_redis
        mock_redis.zcard.return_value = mock_redis
        mock_redis.zadd.return_value = mock_redis
        mock_redis.expire.return_value = mock_redis
        return mock_redis
    
    @pytest.fixture
    def rate_limiter(self, mock_redis):
        """Create rate limiter with mocked Redis."""
        limiter = RateLimiter()
        limiter.redis_client = mock_redis
        return limiter
    
    @pytest.mark.asyncio
    async def test_is_allowed_under_limit(self, rate_limiter, mock_redis):
        """Test request allowed when under limit."""
        # Mock Redis pipeline execution
        mock_redis.execute.return_value = [None, 5, None, None]  # 5 current requests
        
        allowed, info = rate_limiter.is_allowed("test_key", 10, 60)
        
        assert allowed is True
        assert info["limit"] == 10
        assert info["remaining"] == 5
        assert info["retry_after"] == 0
    
    @pytest.mark.asyncio
    async def test_is_allowed_over_limit(self, rate_limiter, mock_redis):
        """Test request blocked when over limit."""
        # Mock Redis pipeline execution
        mock_redis.execute.return_value = [None, 15, None, None]  # 15 current requests
        
        allowed, info = rate_limiter.is_allowed("test_key", 10, 60)
        
        assert allowed is False
        assert info["limit"] == 10
        assert info["remaining"] == 0
        assert info["retry_after"] == 60
    
    @pytest.mark.asyncio
    async def test_is_allowed_redis_error(self, rate_limiter, mock_redis):
        """Test fallback when Redis fails."""
        # Mock Redis error
        mock_redis.execute.side_effect = Exception("Redis connection failed")
        
        allowed, info = rate_limiter.is_allowed("test_key", 10, 60)
        
        # Should allow request when Redis fails
        assert allowed is True
        assert info["limit"] == 10
        assert info["remaining"] == 10

class TestRateLimitMiddleware:
    
    @pytest.fixture
    def mock_request(self):
        """Create mock request."""
        request = Mock(spec=Request)
        request.client.host = "127.0.0.1"
        request.headers = {}
        request.url.path = "/api/v1/chat"
        return request
    
    @pytest.fixture
    def mock_call_next(self):
        """Create mock call_next function."""
        async def call_next(request):
            response = Mock()
            response.headers = {}
            return response
        return call_next
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_allowed(self, mock_request, mock_call_next):
        """Test middleware when request is allowed."""
        with patch('app.core.rate_limiter.rate_limiter') as mock_limiter:
            mock_limiter.is_allowed.return_value = (True, {
                "limit": 20, "remaining": 15, "reset": int(time.time()) + 60, "retry_after": 0
            })
            
            response = await rate_limit_middleware(mock_request, mock_call_next)
            
            # Should call next middleware
            assert response is not None
            assert "X-RateLimit-Limit" in response.headers
            assert response.headers["X-RateLimit-Limit"] == "20"
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_blocked(self, mock_request, mock_call_next):
        """Test middleware when request is blocked."""
        with patch('app.core.rate_limiter.rate_limiter') as mock_limiter:
            mock_limiter.is_allowed.return_value = (False, {
                "limit": 20, "remaining": 0, "reset": int(time.time()) + 60, "retry_after": 60
            })
            
            response = await rate_limit_middleware(mock_request, mock_call_next)
            
            # Should return 429 response
            assert isinstance(response, JSONResponse)
            assert response.status_code == 429
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_health_check_bypass(self, mock_call_next):
        """Test middleware bypasses health check endpoints."""
        request = Mock(spec=Request)
        request.url.path = "/health"
        
        response = await rate_limit_middleware(request, mock_call_next)
        
        # Should bypass rate limiting
        assert response is not None
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_x_forwarded_for(self, mock_call_next):
        """Test middleware uses X-Forwarded-For header."""
        request = Mock(spec=Request)
        request.client.host = "127.0.0.1"
        request.headers = {"x-forwarded-for": "192.168.1.1, 10.0.0.1"}
        request.url.path = "/api/v1/chat"
        
        with patch('app.core.rate_limiter.rate_limiter') as mock_limiter:
            mock_limiter.is_allowed.return_value = (True, {
                "limit": 20, "remaining": 15, "reset": int(time.time()) + 60, "retry_after": 0
            })
            
            await rate_limit_middleware(request, mock_call_next)
            
            # Should use first IP from X-Forwarded-For
            call_args = mock_limiter.is_allowed.call_args[0]
            assert "192.168.1.1" in call_args[0]  # key should contain the forwarded IP