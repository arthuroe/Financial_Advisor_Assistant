from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import asyncio

from backend.models import User, EmailData, HubSpotData
from backend.services.gmail_service import GmailService
from backend.services.hubspot_service import HubSpotService
from backend.services.embedding_service import EmbeddingService

class DataSyncService:
    def __init__(self):
        self.embedding_service = EmbeddingService()

    async def sync_user_emails(self, db: AsyncSession, user: User, days: int = 30) -> int:
        """Sync user's Gmail data to database"""
        try:
            gmail_service = GmailService(user)
            recent_emails = gmail_service.get_recent_emails(days=days)

            synced_count = 0

            for email_data in recent_emails:
                # Check if email already exists
                result = await db.execute(
                    select(EmailData).where(
                        EmailData.gmail_id == email_data['id'],
                        EmailData.user_id == user.id
                    )
                )
                existing_email = result.scalar_one_or_none()

                if not existing_email:
                    # Create new email record
                    email_record = gmail_service.create_email_data_object(email_data)
                    db.add(email_record)
                    await db.flush()  # Get the ID

                    # Create embedding
                    await self.embedding_service.embed_email_data(db, email_record)
                    synced_count += 1

            await db.commit()
            return synced_count

        except Exception as e:
            print(f"Error syncing emails for user {user.id}: {e}")
            await db.rollback()
            return 0

    async def sync_user_hubspot_data(self, db: AsyncSession, user: User) -> int:
        """Sync user's HubSpot data to database"""
        try:
            hubspot_service = HubSpotService(user)
            contacts = await hubspot_service.get_contacts()

            synced_count = 0

            for contact_data in contacts:
                # Check if contact already exists
                result = await db.execute(
                    select(HubSpotData).where(
                        HubSpotData.hubspot_id == str(contact_data['id']),
                        HubSpotData.user_id == user.id,
                        HubSpotData.object_type == 'contact'
                    )
                )
                existing_contact = result.scalar_one_or_none()

                if not existing_contact:
                    # Create new contact record
                    hubspot_record = hubspot_service.create_hubspot_data_object('contact', contact_data)
                    db.add(hubspot_record)
                    await db.flush()

                    # Create embedding
                    await self.embedding_service.embed_hubspot_data(db, hubspot_record)
                    synced_count += 1
                else:
                    # Update existing record
                    existing_contact.properties = contact_data
                    existing_contact.content = hubspot_service.create_hubspot_data_object('contact', contact_data).content

                    # Update embedding
                    await self.embedding_service.embed_hubspot_data(db, existing_contact)

            await db.commit()
            return synced_count

        except Exception as e:
            print(f"Error syncing HubSpot data for user {user.id}: {e}")
            await db.rollback()
            return 0

    async def sync_all_user_data(self, db: AsyncSession, user: User) -> dict:
        """Sync all data for a user"""
        email_count = await self.sync_user_emails(db, user)
        hubspot_count = await self.sync_user_hubspot_data(db, user)

        return {
            "emails_synced": email_count,
            "hubspot_records_synced": hubspot_count,
            "total_synced": email_count + hubspot_count
        }

    async def initial_data_import(self, db: AsyncSession, user: User) -> dict:
        """Perform initial data import for a new user"""
        # Import more historical data for initial setup
        email_count = await self.sync_user_emails(db, user, days=90)  # 3 months
        hubspot_count = await self.sync_user_hubspot_data(db, user)

        return {
            "emails_imported": email_count,
            "hubspot_records_imported": hubspot_count,
            "total_imported": email_count + hubspot_count
        }