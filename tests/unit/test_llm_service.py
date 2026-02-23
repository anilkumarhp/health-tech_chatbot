import pytest
import httpx
from unittest.mock import patch, MagicMock

from app.services.llm_service import llm_service
from app.core.exceptions import LLMServiceException

@pytest.mark.asyncio
async def test_generate_completion_success():
    """Test successful generation of completion."""
    # Mock the httpx client
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "response": "I can help you find a cardiologist. Let me search for available doctors."
    }
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        response = await llm_service.generate_completion("I need a cardiologist")
        
        assert "cardiologist" in response
        assert "help" in response

@pytest.mark.asyncio
async def test_generate_completion_error():
    """Test error handling in completion generation."""
    # Mock the httpx client to raise an exception
    with patch("httpx.AsyncClient.post", side_effect=httpx.RequestError("Connection error")):
        with pytest.raises(LLMServiceException):
            await llm_service.generate_completion("I need a doctor")

@pytest.mark.asyncio
async def test_generate_completion_bad_response():
    """Test handling of bad response from LLM service."""
    # Mock the httpx client
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal server error"
    
    with patch("httpx.AsyncClient.post", return_value=mock_response):
        with pytest.raises(LLMServiceException):
            await llm_service.generate_completion("I need a doctor")

