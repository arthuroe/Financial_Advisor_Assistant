from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from backend.database import get_db
from backend.models import User, OngoingInstruction
from backend.utils.auth import get_current_user
from backend.services.data_sync_service import DataSyncService

router = APIRouter()
data_sync_service = DataSyncService()

class OngoingInstructionCreate(BaseModel):
    instruction: str
    trigger_type: str  # email, calendar, hubspot
    trigger_conditions: Optional[dict] = None

class OngoingInstructionUpdate(BaseModel):
    instruction: Optional[str] = None
    is_active: Optional[bool] = None
    trigger_conditions: Optional[dict] = None

@router.post("/sync")
async def sync_data(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Sync user's data from Gmail and HubSpot"""
    try:
        # Run sync in background
        background_tasks.add_task(
            data_sync_service.sync_all_user_data,
            db,
            current_user
        )

        return {"message": "Data sync started", "status": "in_progress"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting sync: {str(e)}")

@router.post("/initial-import")
async def initial_import(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Perform initial data import for new user"""
    try:
        background_tasks.add_task(
            data_sync_service.initial_data_import,
            db,
            current_user
        )

        return {"message": "Initial import started", "status": "in_progress"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting import: {str(e)}")

@router.get("/status")
async def get_integration_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get integration status for current user"""
    # Count synced data
    from backend.models import EmailData, HubSpotData

    email_count_result = await db.execute(
        select(EmailData).where(EmailData.user_id == current_user.id)
    )
    email_count = len(email_count_result.scalars().all())

    hubspot_count_result = await db.execute(
        select(HubSpotData).where(HubSpotData.user_id == current_user.id)
    )
    hubspot_count = len(hubspot_count_result.scalars().all())

    return {
        "google_connected": bool(current_user.google_tokens),
        "hubspot_connected": bool(current_user.hubspot_tokens),
        "emails_synced": email_count,
        "hubspot_records_synced": hubspot_count,
        "ready_for_chat": bool(current_user.google_tokens and current_user.hubspot_tokens)
    }

@router.post("/instructions")
async def create_ongoing_instruction(
    instruction: OngoingInstructionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create an ongoing instruction"""
    ongoing_instruction = OngoingInstruction(
        user_id=current_user.id,
        instruction=instruction.instruction,
        trigger_type=instruction.trigger_type,
        trigger_conditions=instruction.trigger_conditions
    )

    db.add(ongoing_instruction)
    await db.commit()

    return {
        "id": str(ongoing_instruction.id),
        "instruction": ongoing_instruction.instruction,
        "trigger_type": ongoing_instruction.trigger_type,
        "is_active": ongoing_instruction.is_active,
        "created_at": ongoing_instruction.created_at.isoformat()
    }

@router.get("/instructions")
async def get_ongoing_instructions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's ongoing instructions"""
    result = await db.execute(
        select(OngoingInstruction).where(
            OngoingInstruction.user_id == current_user.id
        ).order_by(OngoingInstruction.created_at.desc())
    )
    instructions = result.scalars().all()

    return [
        {
            "id": str(inst.id),
            "instruction": inst.instruction,
            "trigger_type": inst.trigger_type,
            "trigger_conditions": inst.trigger_conditions,
            "is_active": inst.is_active,
            "created_at": inst.created_at.isoformat()
        }
        for inst in instructions
    ]

@router.patch("/instructions/{instruction_id}")
async def update_ongoing_instruction(
    instruction_id: str,
    updates: OngoingInstructionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update an ongoing instruction"""
    result = await db.execute(
        select(OngoingInstruction).where(
            OngoingInstruction.id == instruction_id,
            OngoingInstruction.user_id == current_user.id
        )
    )
    instruction = result.scalar_one_or_none()

    if not instruction:
        raise HTTPException(status_code=404, detail="Instruction not found")

    if updates.instruction is not None:
        instruction.instruction = updates.instruction
    if updates.is_active is not None:
        instruction.is_active = updates.is_active
    if updates.trigger_conditions is not None:
        instruction.trigger_conditions = updates.trigger_conditions

    await db.commit()

    return {
        "id": str(instruction.id),
        "instruction": instruction.instruction,
        "trigger_type": instruction.trigger_type,
        "trigger_conditions": instruction.trigger_conditions,
        "is_active": instruction.is_active
    }

@router.delete("/instructions/{instruction_id}")
async def delete_ongoing_instruction(
    instruction_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete an ongoing instruction"""
    result = await db.execute(
        select(OngoingInstruction).where(
            OngoingInstruction.id == instruction_id,
            OngoingInstruction.user_id == current_user.id
        )
    )
    instruction = result.scalar_one_or_none()

    if not instruction:
        raise HTTPException(status_code=404, detail="Instruction not found")

    await db.delete(instruction)
    await db.commit()

    return {"message": "Instruction deleted successfully"}