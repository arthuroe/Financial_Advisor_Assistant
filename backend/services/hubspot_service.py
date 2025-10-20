import httpx
from typing import List, Dict, Optional
import json

from backend.models import User, HubSpotData

class HubSpotService:
    def __init__(self, user: User):
        self.user = user
        if not user.hubspot_tokens:
            raise ValueError("User has no HubSpot tokens")

        self.access_token = user.hubspot_tokens["access_token"]
        self.base_url = "https://api.hubapi.com"

    async def _make_request(self, method: str, endpoint: str, data: Dict = None) -> Optional[Dict]:
        """Make authenticated request to HubSpot API"""
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient() as client:
            try:
                if method.upper() == "GET":
                    response = await client.get(f"{self.base_url}{endpoint}", headers=headers)
                elif method.upper() == "POST":
                    response = await client.post(
                        f"{self.base_url}{endpoint}",
                        headers=headers,
                        json=data
                    )
                elif method.upper() == "PATCH":
                    response = await client.patch(
                        f"{self.base_url}{endpoint}",
                        headers=headers,
                        json=data
                    )

                if response.status_code == 200 or response.status_code == 201:
                    return response.json()
                else:
                    print(f"HubSpot API error: {response.status_code} - {response.text}")
                    return None
            except Exception as e:
                print(f"Error making HubSpot request: {e}")
                return None

    async def get_contacts(self, limit: int = 100) -> List[Dict]:
        """Get all contacts from HubSpot"""
        endpoint = f"/crm/v3/objects/contacts?limit={limit}"
        response = await self._make_request("GET", endpoint)

        if response and "results" in response:
            return [self._parse_contact(contact) for contact in response["results"]]
        return []

    def _parse_contact(self, contact: Dict) -> Dict:
        """Parse HubSpot contact into structured format"""
        properties = contact.get("properties", {})

        return {
            "id": contact["id"],
            "email": properties.get("email"),
            "firstname": properties.get("firstname"),
            "lastname": properties.get("lastname"),
            "company": properties.get("company"),
            "phone": properties.get("phone"),
            "jobtitle": properties.get("jobtitle"),
            "city": properties.get("city"),
            "state": properties.get("state"),
            "country": properties.get("country"),
            "website": properties.get("website"),
            "lifecyclestage": properties.get("lifecyclestage"),
            "createdate": properties.get("createdate"),
            "lastmodifieddate": properties.get("lastmodifieddate"),
            "notes": properties.get("notes_last_contacted") or properties.get("notes_last_updated"),
            "properties": properties
        }

    async def search_contacts(self, query: str) -> List[Dict]:
        """Search contacts by query"""
        endpoint = "/crm/v3/objects/contacts/search"
        search_data = {
            "query": query,
            "limit": 20,
            "properties": [
                "email", "firstname", "lastname", "company", "phone",
                "jobtitle", "city", "state", "country", "website",
                "lifecyclestage", "createdate", "lastmodifieddate"
            ]
        }

        response = await self._make_request("POST", endpoint, search_data)

        if response and "results" in response:
            return [self._parse_contact(contact) for contact in response["results"]]
        return []

    async def get_contact_by_email(self, email: str) -> Optional[Dict]:
        """Get contact by email address"""
        contacts = await self.search_contacts(email)
        for contact in contacts:
            if contact.get("email", "").lower() == email.lower():
                return contact
        return None

    async def create_contact(self, contact_data: Dict) -> Optional[Dict]:
        """Create a new contact in HubSpot"""
        endpoint = "/crm/v3/objects/contacts"

        # Map common fields to HubSpot properties
        properties = {}
        field_mapping = {
            "email": "email",
            "first_name": "firstname",
            "last_name": "lastname",
            "company": "company",
            "phone": "phone",
            "job_title": "jobtitle",
            "city": "city",
            "state": "state",
            "country": "country",
            "website": "website"
        }

        for key, hubspot_property in field_mapping.items():
            if key in contact_data:
                properties[hubspot_property] = contact_data[key]

        data = {"properties": properties}
        response = await self._make_request("POST", endpoint, data)

        if response:
            return self._parse_contact(response)
        return None

    async def update_contact(self, contact_id: str, updates: Dict) -> Optional[Dict]:
        """Update an existing contact"""
        endpoint = f"/crm/v3/objects/contacts/{contact_id}"

        properties = {}
        field_mapping = {
            "email": "email",
            "first_name": "firstname",
            "last_name": "lastname",
            "company": "company",
            "phone": "phone",
            "job_title": "jobtitle",
            "notes": "notes_last_contacted"
        }

        for key, hubspot_property in field_mapping.items():
            if key in updates:
                properties[hubspot_property] = updates[key]

        data = {"properties": properties}
        response = await self._make_request("PATCH", endpoint, data)

        if response:
            return self._parse_contact(response)
        return None

    async def add_note_to_contact(self, contact_id: str, note: str) -> bool:
        """Add a note to a contact"""
        endpoint = "/crm/v3/objects/notes"

        data = {
            "properties": {
                "hs_note_body": note,
                "hs_timestamp": int(datetime.utcnow().timestamp() * 1000)
            },
            "associations": [
                {
                    "to": {"id": contact_id},
                    "types": [{"associationCategory": "HUBSPOT_DEFINED", "associationTypeId": 202}]
                }
            ]
        }

        response = await self._make_request("POST", endpoint, data)
        return response is not None

    async def get_contact_notes(self, contact_id: str) -> List[Dict]:
        """Get notes associated with a contact"""
        endpoint = f"/crm/v3/objects/contacts/{contact_id}/associations/notes"
        response = await self._make_request("GET", endpoint)

        if response and "results" in response:
            note_ids = [result["id"] for result in response["results"]]

            # Get note details
            notes = []
            for note_id in note_ids:
                note_endpoint = f"/crm/v3/objects/notes/{note_id}"
                note_response = await self._make_request("GET", note_endpoint)
                if note_response:
                    notes.append({
                        "id": note_response["id"],
                        "body": note_response["properties"].get("hs_note_body"),
                        "timestamp": note_response["properties"].get("hs_timestamp"),
                        "created_date": note_response["properties"].get("createdate")
                    })

            return notes
        return []

    def create_hubspot_data_object(self, object_type: str, hubspot_data: Dict) -> HubSpotData:
        """Create HubSpotData object from API response"""
        # Create searchable content from the object
        content_parts = []

        if object_type == "contact":
            content_parts.extend([
                hubspot_data.get("firstname", ""),
                hubspot_data.get("lastname", ""),
                hubspot_data.get("email", ""),
                hubspot_data.get("company", ""),
                hubspot_data.get("jobtitle", ""),
                hubspot_data.get("notes", "")
            ])
        elif object_type == "note":
            content_parts.append(hubspot_data.get("body", ""))

        content = " ".join(filter(None, content_parts))

        return HubSpotData(
            user_id=self.user.id,
            hubspot_id=str(hubspot_data["id"]),
            object_type=object_type,
            properties=hubspot_data,
            content=content
        )