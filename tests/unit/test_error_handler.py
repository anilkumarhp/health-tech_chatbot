import pytest
from app.core.error_handler import error_handler

class TestErrorHandler:
    
    def test_get_user_friendly_error_service_unavailable(self):
        """Test service unavailable error message."""
        result = error_handler.get_user_friendly_error("service_unavailable")
        
        assert result["intent"] == "error"
        assert result["error_type"] == "service_unavailable"
        assert "trouble connecting" in result["response"].lower()
        assert "suggestion" in result
    
    def test_get_user_friendly_error_authentication_required(self):
        """Test authentication required error message."""
        result = error_handler.get_user_friendly_error("authentication_required")
        
        assert result["intent"] == "error"
        assert result["error_type"] == "authentication_required"
        assert "logged in" in result["response"].lower()
        assert "log in" in result["suggestion"].lower()
    
    def test_get_user_friendly_error_rate_limit_exceeded(self):
        """Test rate limit exceeded error message."""
        context = {"retry_after": 30}
        result = error_handler.get_user_friendly_error("rate_limit_exceeded", context)
        
        assert result["intent"] == "error"
        assert result["error_type"] == "rate_limit_exceeded"
        assert "too quickly" in result["response"].lower()
        assert "30 seconds" in result["response"]
    
    def test_get_user_friendly_error_unknown_error(self):
        """Test unknown error fallback."""
        result = error_handler.get_user_friendly_error("unknown_error")
        
        assert result["intent"] == "error"
        assert result["error_type"] == "unknown_error"
        assert "unexpected" in result["response"].lower()
        assert "suggestion" in result
    
    def test_handle_external_service_error_404(self):
        """Test handling 404 external service error."""
        result = error_handler.handle_external_service_error("hospital_service", 404)
        
        assert result["intent"] == "error"
        assert "trouble connecting" in result["response"].lower()
    
    def test_handle_external_service_error_401(self):
        """Test handling 401 external service error."""
        result = error_handler.handle_external_service_error("user_service", 401)
        
        assert result["intent"] == "error"
        assert result["error_type"] == "authentication_required"
    
    def test_handle_external_service_error_429(self):
        """Test handling 429 external service error."""
        result = error_handler.handle_external_service_error("api_service", 429)
        
        assert result["intent"] == "error"
        assert result["error_type"] == "rate_limit_exceeded"
    
    def test_handle_external_service_error_500(self):
        """Test handling 500 external service error."""
        result = error_handler.handle_external_service_error("external_service", 500)
        
        assert result["intent"] == "error"
        assert result["error_type"] == "service_unavailable"
    
    def test_get_fallback_response(self):
        """Test fallback response."""
        result = error_handler.get_fallback_response()
        
        assert result["intent"] == "general"
        assert "here to help" in result["response"].lower()
        assert "suggestions" in result
        assert len(result["suggestions"]) > 0
        assert "Book an appointment" in result["suggestions"]
    
    def test_log_error(self):
        """Test error logging (should not raise exception)."""
        try:
            error_handler.log_error(ValueError("test error"), {"context": "test"})
        except Exception:
            pytest.fail("log_error should not raise exceptions")