from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from uuid import UUID
import logging

from app.db.base import get_db
from app.services import conversation_service
from app.core.exceptions import ConversationNotFoundException

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/conversations/user/{user_id}")
async def get_user_conversations(user_id: str, db: AsyncSession = Depends(get_db)):
    """Get all conversations for a user."""
    try:
        conversations = await conversation_service.get_user_conversations(db, user_id)
        return [
            {
                "id": str(conv.id),
                "user_id": conv.user_id,
                "summary": await conversation_service.get_conversation_summary(db, conv.id),
                "created_at": conv.created_at.isoformat(),
                "updated_at": conv.updated_at.isoformat()
            }
            for conv in conversations
        ]
    except Exception as e:
        logger.error(f"Error getting conversations: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, db: AsyncSession = Depends(get_db)):
    """Get a conversation by ID."""
    try:
        conv_uuid = UUID(conversation_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid conversation ID format")
    
    try:
        # Get conversation
        from sqlalchemy import select
        from app.db.models.conversation import Conversation
        
        result = await db.execute(select(Conversation).where(Conversation.id == conv_uuid))
        conversation = result.scalar_one_or_none()
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Get messages
        messages = await conversation_service.get_conversation_messages(db, conv_uuid)
        
        return {
            "id": str(conversation.id),
            "user_id": conversation.user_id,
            "context": conversation.context,
            "messages": [
                {
                    "role": msg.role,
                    "content": msg.content,
                    "created_at": msg.created_at.isoformat()
                }
                for msg in messages
            ],
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
