import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data

@pytest.mark.asyncio
async def test_chat_endpoint_basic(client: AsyncClient):
    """Test basic chat functionality."""
    chat_request = {
        "messages": [
            {"role": "user", "content": "Hello, I need help"}
        ]
    }
    
    response = await client.post("/api/v1/chat", json=chat_request)
    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert "intent" in data