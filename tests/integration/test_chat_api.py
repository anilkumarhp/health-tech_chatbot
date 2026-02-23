import pytest
import uuid
from unittest.mock import patch

from app.db.models.conversation import Conversation, Message
from app.services.chat_service import chat_service

@pytest.mark.asyncio
async def test_chat_endpoint(client):
    """Test the chat endpoint."""
    # Mock the chat service
    with patch("app.services.chat_service.chat_service.process_message") as mock_process:
        mock_process.return_value = {
            "response": "I can help you find a cardiologist. Here are some options:",
            "intent": "appointment",
            "conversation_id": "test-conv-id"
        }
        
        # Send a chat message
        response = await client.post(
            "/api/v1/chat",
            json={
                "messages": [
                    {"role": "user", "content": "I need a cardiologist"}
                ]
            }
        )
        
        # Check the response
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "intent" in data
        assert data["intent"] == "appointment"

@pytest.mark.asyncio
async def test_chat_endpoint_with_existing_conversation(client):
    """Test the chat endpoint with an existing conversation."""
    conversation_id = "test-conv-id"
    
    # Mock the chat service
    with patch("app.services.chat_service.chat_service.process_message") as mock_process:
        mock_process.return_value = {
            "response": "I can help you find a cardiologist.",
            "intent": "appointment",
            "conversation_id": conversation_id
        }
        
        # Send a chat message
        response = await client.post(
            "/api/v1/chat",
            json={
                "messages": [
                    {"role": "user", "content": "I need a cardiologist"}
                ],
                "conversation_id": conversation_id
            }
        )
        
        # Check the response
        assert response.status_code == 200
        data = response.json()
        assert data["conversation_id"] == conversation_id

@pytest.mark.asyncio
async def test_chat_endpoint_error_handling(client):
    """Test error handling in the chat endpoint."""
    # Mock the chat service to raise an exception
    with patch("app.services.chat_service.chat_service.process_message", side_effect=Exception("Test error")):
        # Send a chat message
        response = await client.post(
            "/api/v1/chat",
            json={
                "messages": [
                    {"role": "user", "content": "I need a cardiologist"}
                ]
            }
        )
        
        # Check the response
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data

@pytest.mark.asyncio
async def test_chat_endpoint_invalid_conversation_id(client):
    """Test the chat endpoint with an invalid conversation ID."""
    # Mock the chat service
    with patch("app.services.chat_service.chat_service.process_message") as mock_process:
        mock_process.return_value = {
            "response": "I can help you find a cardiologist.",
            "intent": "appointment",
            "conversation_id": "new-conv-id"
        }
        
        # Send a chat message with an invalid conversation ID
        response = await client.post(
            "/api/v1/chat",
            json={
                "messages": [
                    {"role": "user", "content": "I need a cardiologist"}
                ],
                "conversation_id": "invalid-uuid"
            }
        )
        
        # Check the response - should create a new conversation
        assert response.status_code == 200
        data = response.json()
        assert "conversation_id" in data