from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
from typing import List, Optional
import json

from backend.database import get_db
from backend.models import User, Conversation, Message
from backend.utils.auth import get_current_user
from backend.services.ai_agent import AIAgent

router = APIRouter()
ai_agent = AIAgent()

class ChatMessage(BaseModel):
    content: str
    conversation_id: Optional[str] = None

class ChatResponse(BaseModel):
    content: str
    conversation_id: str
    message_id: str
    tool_calls: Optional[List] = None
    tool_results: Optional[List] = None

@router.post("/message", response_model=ChatResponse)
async def send_message(
    message: ChatMessage,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Send a message to the AI agent"""
    try:
        # Get or create conversation
        conversation = None
        if message.conversation_id:
            result = await db.execute(
                select(Conversation).where(
                    Conversation.id == message.conversation_id,
                    Conversation.user_id == current_user.id
                )
            )
            conversation = result.scalar_one_or_none()

        if not conversation:
            conversation = Conversation(
                user_id=current_user.id,
                title=message.content[:50] + "..." if len(message.content) > 50 else message.content
            )
            db.add(conversation)
            await db.flush()

        # Get conversation history
        history_result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at)
        )
        history_messages = history_result.scalars().all()

        # Format history for AI
        conversation_history = []
        for hist_msg in history_messages:
            conversation_history.append({
                "role": hist_msg.role,
                "content": hist_msg.content
            })

        # Save user message
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=message.content
        )
        db.add(user_message)

        # Process with AI agent
        ai_response = await ai_agent.process_message(
            message.content,
            current_user,
            db,
            conversation_history
        )

        # Save assistant message
        assistant_message = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=ai_response["content"],
            tool_calls=ai_response.get("tool_calls"),
            tool_results=ai_response.get("tool_results")
        )
        db.add(assistant_message)

        await db.commit()

        return ChatResponse(
            content=ai_response["content"],
            conversation_id=str(conversation.id),
            message_id=str(assistant_message.id),
            tool_calls=ai_response.get("tool_calls"),
            tool_results=ai_response.get("tool_results")
        )

    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

@router.get("/conversations")
async def get_conversations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's conversations"""
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(desc(Conversation.updated_at))
    )
    conversations = result.scalars().all()

    return [
        {
            "id": str(conv.id),
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat()
        }
        for conv in conversations
    ]

@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get messages from a conversation"""
    # Verify conversation belongs to user
    conv_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )
    conversation = conv_result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Get messages
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()

    return [
        {
            "id": str(msg.id),
            "role": msg.role,
            "content": msg.content,
            "tool_calls": msg.tool_calls,
            "tool_results": msg.tool_results,
            "created_at": msg.created_at.isoformat()
        }
        for msg in messages
    ]

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a conversation"""
    # Verify conversation belongs to user
    result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == current_user.id
        )
    )
    conversation = result.scalar_one_or_none()

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # Delete messages first (due to foreign key constraints)
    await db.execute(
        select(Message).where(Message.conversation_id == conversation_id)
    )

    # Delete conversation
    await db.delete(conversation)
    await db.commit()

    return {"message": "Conversation deleted successfully"}