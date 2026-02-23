from fastapi import APIRouter, Depends, HTTPException, Header
from typing import List, Optional
from pydantic import BaseModel, Field, validator
from sqlalchemy.ext.asyncio import AsyncSession
import logging
from app.services.chat_service import chat_service
from app.core.exceptions import InvalidInputException
from app.db.base import get_db

router = APIRouter()
logger = logging.getLogger(__name__)

class Message(BaseModel):
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str = Field(..., min_length=1, max_length=4000)
    
    @validator('content')
    def validate_content(cls, v):
        if not v.strip():
            raise ValueError('Content cannot be empty or whitespace only')
        return v.strip()

class ChatRequest(BaseModel):
    messages: List[Message] = Field(..., min_items=1, max_items=50)
    conversation_id: Optional[str] = Field(None, max_length=100)
    
    @validator('messages')
    def validate_messages(cls, v):
        if not any(msg.role == 'user' for msg in v):
            raise ValueError('At least one user message is required')
        return v

class ChatResponse(BaseModel):
    response: str
    conversation_id: Optional[str] = None
    intent: Optional[str] = None
    requires_auth: Optional[bool] = False
    hospitals: Optional[List[dict]] = None
    doctors: Optional[List[dict]] = None
    slots: Optional[List[dict]] = None

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: AsyncSession = Depends(get_db), authorization: Optional[str] = Header(None)):
    """
    Process a chat request and generate a response.
    """
    try:
        # Validate request
        if not request.messages:
            raise InvalidInputException("No messages provided")
        
        # Extract token if provided
        token = None
        if authorization and authorization.startswith("Bearer "):
            token = authorization.replace("Bearer ", "")
        
        # Convert Pydantic models to dictionaries
        messages = [{"role": msg.role, "content": msg.content} for msg in request.messages]
        
        # Get the latest user message
        latest_user_message = next((msg["content"] for msg in reversed(messages) if msg["role"] == "user"), "")
        
        if not latest_user_message:
            raise InvalidInputException("No user message found")
        
        # Process the message
        result = await chat_service.process_message(
            latest_user_message, 
            messages, 
            token, 
            db=db, 
            conversation_id=request.conversation_id
        )
        
        return ChatResponse(
            response=result["response"],
            conversation_id=result.get("conversation_id", request.conversation_id),
            intent=result.get("intent"),
            requires_auth=result.get("requires_auth", False),
            hospitals=result.get("hospitals"),
            doctors=result.get("doctors"),
            slots=result.get("slots")
        )
    except InvalidInputException:
        raise
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/health")
async def health_check():
    """
    Health check endpoint.
    """
    return {"status": "ok", "service": "chatbot-api"}