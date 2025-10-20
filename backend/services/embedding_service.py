from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from pgvector.sqlalchemy import Vector

from backend.models import EmailData, HubSpotData, User
from backend.config import settings

class EmbeddingService:
    def __init__(self):
        self.model = SentenceTransformer(settings.EMBEDDING_MODEL)

    def create_embedding(self, text: str) -> List[float]:
        """Create embedding for given text"""
        if not text or not text.strip():
            return [0.0] * settings.VECTOR_DIMENSION

        embedding = self.model.encode([text])[0]
        return embedding.tolist()

    async def embed_email_data(self, db: AsyncSession, email_data: EmailData):
        """Create and store embedding for email data"""
        # Combine relevant text fields for embedding
        text_content = f"{email_data.subject or ''} {email_data.body or ''} {email_data.sender or ''}"
        embedding = self.create_embedding(text_content)

        email_data.embedding = embedding
        await db.commit()

    async def embed_hubspot_data(self, db: AsyncSession, hubspot_data: HubSpotData):
        """Create and store embedding for HubSpot data"""
        embedding = self.create_embedding(hubspot_data.content or "")
        hubspot_data.embedding = embedding
        await db.commit()

    async def search_similar_emails(
        self,
        db: AsyncSession,
        query: str,
        user_id: str,
        limit: int = 10,
        similarity_threshold: float = 0.7
    ) -> List[EmailData]:
        """Search for similar emails using vector similarity"""
        query_embedding = self.create_embedding(query)

        # Use pgvector for similarity search
        sql = text("""
            SELECT *, 1 - (embedding <=> :query_embedding) as similarity
            FROM email_data
            WHERE user_id = :user_id
            AND embedding IS NOT NULL
            AND 1 - (embedding <=> :query_embedding) > :threshold
            ORDER BY similarity DESC
            LIMIT :limit
        """)

        result = await db.execute(
            sql,
            {
                "query_embedding": query_embedding,
                "user_id": user_id,
                "threshold": similarity_threshold,
                "limit": limit
            }
        )

        rows = result.fetchall()
        email_ids = [row[0] for row in rows]  # First column is ID

        if not email_ids:
            return []

        # Get full EmailData objects
        email_result = await db.execute(
            select(EmailData).where(EmailData.id.in_(email_ids))
        )
        return email_result.scalars().all()

    async def search_similar_hubspot_data(
        self,
        db: AsyncSession,
        query: str,
        user_id: str,
        limit: int = 10,
        similarity_threshold: float = 0.7
    ) -> List[HubSpotData]:
        """Search for similar HubSpot data using vector similarity"""
        query_embedding = self.create_embedding(query)

        sql = text("""
            SELECT *, 1 - (embedding <=> :query_embedding) as similarity
            FROM hubspot_data
            WHERE user_id = :user_id
            AND embedding IS NOT NULL
            AND 1 - (embedding <=> :query_embedding) > :threshold
            ORDER BY similarity DESC
            LIMIT :limit
        """)

        result = await db.execute(
            sql,
            {
                "query_embedding": query_embedding,
                "user_id": user_id,
                "threshold": similarity_threshold,
                "limit": limit
            }
        )

        rows = result.fetchall()
        hubspot_ids = [row[0] for row in rows]

        if not hubspot_ids:
            return []

        hubspot_result = await db.execute(
            select(HubSpotData).where(HubSpotData.id.in_(hubspot_ids))
        )
        return hubspot_result.scalars().all()

    async def get_context_for_query(
        self,
        db: AsyncSession,
        query: str,
        user_id: str,
        max_emails: int = 5,
        max_hubspot: int = 5
    ) -> str:
        """Get relevant context for a query from emails and HubSpot data"""
        # Search for relevant emails
        similar_emails = await self.search_similar_emails(
            db, query, user_id, limit=max_emails
        )

        # Search for relevant HubSpot data
        similar_hubspot = await self.search_similar_hubspot_data(
            db, query, user_id, limit=max_hubspot
        )

        # Format context
        context_parts = []

        if similar_emails:
            context_parts.append("=== RELEVANT EMAILS ===")
            for email in similar_emails:
                email_context = f"""
Subject: {email.subject}
From: {email.sender}
Date: {email.date}
Content: {email.body[:500]}...
---
"""
                context_parts.append(email_context)

        if similar_hubspot:
            context_parts.append("\n=== RELEVANT CONTACTS/DATA ===")
            for data in similar_hubspot:
                if data.object_type == "contact":
                    props = data.properties
                    contact_context = f"""
Contact: {props.get('firstname', '')} {props.get('lastname', '')}
Email: {props.get('email', '')}
Company: {props.get('company', '')}
Notes: {data.content[:300]}...
---
"""
                    context_parts.append(contact_context)

        return "\n".join(context_parts) if context_parts else "No relevant context found."