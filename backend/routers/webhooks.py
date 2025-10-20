from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import json
import hmac
import hashlib
from typing import Dict, Any

from backend.database import get_db
from backend.models import User
from backend.services.ai_agent import AIAgent
from backend.services.data_sync_service import DataSyncService

router = APIRouter()
ai_agent = AIAgent()
data_sync_service = DataSyncService()

@router.post("/gmail")
async def gmail_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle Gmail webhook notifications"""
    try:
        body = await request.body()
        data = json.loads(body)

        # Gmail sends notifications in this format:
        # {"message": {"data": "base64-encoded-data", "messageId": "..."}}

        if "message" in data and "data" in data["message"]:
            import base64
            decoded_data = base64.b64decode(data["message"]["data"]).decode("utf-8")
            notification_data = json.loads(decoded_data)

            # Extract user information (you'd need to map this to your users)
            # For now, we'll process for all users - in production, you'd identify the specific user

            # Trigger proactive AI processing
            await process_gmail_notification(db, notification_data)

        return {"status": "processed"}

    except Exception as e:
        print(f"Error processing Gmail webhook: {e}")
        raise HTTPException(status_code=500, detail="Error processing webhook")

@router.post("/calendar")
async def calendar_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle Google Calendar webhook notifications"""
    try:
        body = await request.body()
        # Calendar webhooks come with headers containing the resource information
        resource_id = request.headers.get("x-goog-resource-id")
        resource_uri = request.headers.get("x-goog-resource-uri")
        resource_state = request.headers.get("x-goog-resource-state")

        if resource_state in ["exists", "not_exists"]:
            # Process calendar changes
            await process_calendar_notification(db, {
                "resource_id": resource_id,
                "resource_uri": resource_uri,
                "state": resource_state
            })

        return {"status": "processed"}

    except Exception as e:
        print(f"Error processing Calendar webhook: {e}")
        raise HTTPException(status_code=500, detail="Error processing webhook")

@router.post("/hubspot")
async def hubspot_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Handle HubSpot webhook notifications"""
    try:
        body = await request.body()
        data = json.loads(body)

        # HubSpot webhook format varies by subscription type
        # Common format: [{"eventId": ..., "subscriptionId": ..., "propertyName": ..., "objectId": ...}]

        for event in data:
            await process_hubspot_notification(db, event)

        return {"status": "processed"}

    except Exception as e:
        print(f"Error processing HubSpot webhook: {e}")
        raise HTTPException(status_code=500, detail="Error processing webhook")

async def process_gmail_notification(db: AsyncSession, notification_data: Dict[str, Any]):
    """Process Gmail notification and trigger AI agent if needed"""
    try:
        # Get all users (in production, you'd identify the specific user)
        result = await db.execute(select(User).where(User.google_tokens.isnot(None)))
        users = result.scalars().all()

        for user in users:
            # Check for ongoing instructions related to email
            ongoing_result = await db.execute(
                select(OngoingInstruction).where(
                    OngoingInstruction.user_id == user.id,
                    OngoingInstruction.trigger_type == "email",
                    OngoingInstruction.is_active == True
                )
            )
            ongoing_instructions = ongoing_result.scalars().all()

            if ongoing_instructions:
                # Sync latest emails first
                await data_sync_service.sync_user_emails(db, user, days=1)

                # Process with AI agent
                context = f"New email notification received. Check for any actions needed based on ongoing instructions."

                await ai_agent.process_message(
                    context,
                    user,
                    db
                )

    except Exception as e:
        print(f"Error processing Gmail notification: {e}")

async def process_calendar_notification(db: AsyncSession, notification_data: Dict[str, Any]):
    """Process Calendar notification and trigger AI agent if needed"""
    try:
        # Get all users with calendar access
        result = await db.execute(select(User).where(User.google_tokens.isnot(None)))
        users = result.scalars().all()

        for user in users:
            # Check for ongoing instructions related to calendar
            ongoing_result = await db.execute(
                select(OngoingInstruction).where(
                    OngoingInstruction.user_id == user.id,
                    OngoingInstruction.trigger_type == "calendar",
                    OngoingInstruction.is_active == True
                )
            )
            ongoing_instructions = ongoing_result.scalars().all()

            if ongoing_instructions:
                context = f"Calendar event notification: {notification_data['state']}. Check for any actions needed."

                await ai_agent.process_message(
                    context,
                    user,
                    db
                )

    except Exception as e:
        print(f"Error processing Calendar notification: {e}")

async def process_hubspot_notification(db: AsyncSession, event_data: Dict[str, Any]):
    """Process HubSpot notification and trigger AI agent if needed"""
    try:
        # Get all users with HubSpot access
        result = await db.execute(select(User).where(User.hubspot_tokens.isnot(None)))
        users = result.scalars().all()

        for user in users:
            # Check for ongoing instructions related to HubSpot
            ongoing_result = await db.execute(
                select(OngoingInstruction).where(
                    OngoingInstruction.user_id == user.id,
                    OngoingInstruction.trigger_type == "hubspot",
                    OngoingInstruction.is_active == True
                )
            )
            ongoing_instructions = ongoing_result.scalars().all()

            if ongoing_instructions:
                # Sync latest HubSpot data
                await data_sync_service.sync_user_hubspot_data(db, user)

                context = f"HubSpot notification: Object {event_data.get('objectId')} was modified. Check for any actions needed."

                await ai_agent.process_message(
                    context,
                    user,
                    db
                )

    except Exception as e:
        print(f"Error processing HubSpot notification: {e}")

# Verification endpoints for webhook setup
@router.get("/gmail/verify")
async def verify_gmail_webhook():
    """Verification endpoint for Gmail webhook setup"""
    return {"status": "verified"}

@router.get("/calendar/verify")
async def verify_calendar_webhook():
    """Verification endpoint for Calendar webhook setup"""
    return {"status": "verified"}

@router.get("/hubspot/verify")
async def verify_hubspot_webhook():
    """Verification endpoint for HubSpot webhook setup"""
    return {"status": "verified"}