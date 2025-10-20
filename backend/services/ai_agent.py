import openai
import json
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.models import User, Task, OngoingInstruction
from backend.services.gmail_service import GmailService
from backend.services.calendar_service import CalendarService
from backend.services.hubspot_service import HubSpotService
from backend.services.embedding_service import EmbeddingService

class AIAgent:
    def __init__(self):
        openai.api_key = settings.OPENAI_API_KEY
        self.embedding_service = EmbeddingService()

    def get_tools_definition(self) -> List[Dict]:
        """Define available tools for the AI agent"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "search_emails",
                    "description": "Search through emails for specific information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query for emails"
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "search_contacts",
                    "description": "Search through HubSpot contacts for specific information",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query for contacts"
                            }
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "send_email",
                    "description": "Send an email to someone",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "to": {
                                "type": "string",
                                "description": "Recipient email address"
                            },
                            "subject": {
                                "type": "string",
                                "description": "Email subject"
                            },
                            "body": {
                                "type": "string",
                                "description": "Email body content"
                            },
                            "reply_to_message_id": {
                                "type": "string",
                                "description": "ID of message to reply to (optional)"
                            }
                        },
                        "required": ["to", "subject", "body"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "schedule_meeting",
                    "description": "Schedule a meeting or calendar event",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "summary": {
                                "type": "string",
                                "description": "Meeting title/summary"
                            },
                            "start_time": {
                                "type": "string",
                                "description": "Start time in ISO format"
                            },
                            "duration_minutes": {
                                "type": "number",
                                "description": "Meeting duration in minutes"
                            },
                            "attendees": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "List of attendee email addresses"
                            },
                            "description": {
                                "type": "string",
                                "description": "Meeting description"
                            }
                        },
                        "required": ["summary", "start_time", "duration_minutes"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "find_available_times",
                    "description": "Find available time slots for scheduling",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "duration_minutes": {
                                "type": "number",
                                "description": "Required duration in minutes"
                            },
                            "days_ahead": {
                                "type": "number",
                                "description": "Number of days to look ahead (default 7)"
                            }
                        },
                        "required": ["duration_minutes"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "create_hubspot_contact",
                    "description": "Create a new contact in HubSpot CRM",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "email": {
                                "type": "string",
                                "description": "Contact email address"
                            },
                            "first_name": {
                                "type": "string",
                                "description": "Contact first name"
                            },
                            "last_name": {
                                "type": "string",
                                "description": "Contact last name"
                            },
                            "company": {
                                "type": "string",
                                "description": "Contact company"
                            },
                            "phone": {
                                "type": "string",
                                "description": "Contact phone number"
                            }
                        },
                        "required": ["email"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "add_contact_note",
                    "description": "Add a note to a HubSpot contact",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "contact_email": {
                                "type": "string",
                                "description": "Contact email address"
                            },
                            "note": {
                                "type": "string",
                                "description": "Note content"
                            }
                        },
                        "required": ["contact_email", "note"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "create_task",
                    "description": "Create a task for later execution",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "description": {
                                "type": "string",
                                "description": "Task description"
                            },
                            "task_type": {
                                "type": "string",
                                "description": "Type of task (email, calendar, hubspot, etc.)"
                            },
                            "context": {
                                "type": "object",
                                "description": "Task context data"
                            },
                            "due_date": {
                                "type": "string",
                                "description": "Due date in ISO format (optional)"
                            }
                        },
                        "required": ["description", "task_type"]
                    }
                }
            }
        ]

    async def execute_tool_call(
        self,
        tool_call: Dict,
        user: User,
        db: AsyncSession
    ) -> Dict:
        """Execute a tool call and return the result"""
        function_name = tool_call["function"]["name"]
        arguments = json.loads(tool_call["function"]["arguments"])

        try:
            if function_name == "search_emails":
                return await self._search_emails(arguments["query"], user, db)

            elif function_name == "search_contacts":
                return await self._search_contacts(arguments["query"], user, db)

            elif function_name == "send_email":
                return await self._send_email(arguments, user)

            elif function_name == "schedule_meeting":
                return await self._schedule_meeting(arguments, user)

            elif function_name == "find_available_times":
                return await self._find_available_times(arguments, user)

            elif function_name == "create_hubspot_contact":
                return await self._create_hubspot_contact(arguments, user)

            elif function_name == "add_contact_note":
                return await self._add_contact_note(arguments, user)

            elif function_name == "create_task":
                return await self._create_task(arguments, user, db)

            else:
                return {"error": f"Unknown function: {function_name}"}

        except Exception as e:
            return {"error": f"Error executing {function_name}: {str(e)}"}

    async def _search_emails(self, query: str, user: User, db: AsyncSession) -> Dict:
        """Search emails using RAG"""
        try:
            similar_emails = await self.embedding_service.search_similar_emails(
                db, query, str(user.id), limit=5
            )

            results = []
            for email in similar_emails:
                results.append({
                    "subject": email.subject,
                    "sender": email.sender,
                    "date": email.date.isoformat() if email.date else None,
                    "body_preview": email.body[:200] + "..." if email.body else ""
                })

            return {"results": results, "count": len(results)}

        except Exception as e:
            return {"error": f"Error searching emails: {str(e)}"}

    async def _search_contacts(self, query: str, user: User, db: AsyncSession) -> Dict:
        """Search HubSpot contacts using RAG"""
        try:
            similar_hubspot = await self.embedding_service.search_similar_hubspot_data(
                db, query, str(user.id), limit=5
            )

            results = []
            for data in similar_hubspot:
                if data.object_type == "contact":
                    props = data.properties
                    results.append({
                        "name": f"{props.get('firstname', '')} {props.get('lastname', '')}".strip(),
                        "email": props.get('email'),
                        "company": props.get('company'),
                        "phone": props.get('phone'),
                        "content": data.content[:200] + "..." if data.content else ""
                    })

            return {"results": results, "count": len(results)}

        except Exception as e:
            return {"error": f"Error searching contacts: {str(e)}"}

    async def _send_email(self, arguments: Dict, user: User) -> Dict:
        """Send an email"""
        try:
            gmail_service = GmailService(user)
            success = gmail_service.send_email(
                to=arguments["to"],
                subject=arguments["subject"],
                body=arguments["body"],
                reply_to_message_id=arguments.get("reply_to_message_id")
            )

            if success:
                return {"success": True, "message": f"Email sent to {arguments['to']}"}
            else:
                return {"success": False, "error": "Failed to send email"}

        except Exception as e:
            return {"error": f"Error sending email: {str(e)}"}

    async def _schedule_meeting(self, arguments: Dict, user: User) -> Dict:
        """Schedule a calendar meeting"""
        try:
            calendar_service = CalendarService(user)

            start_time = datetime.fromisoformat(arguments["start_time"].replace('Z', '+00:00'))
            end_time = start_time + timedelta(minutes=arguments["duration_minutes"])

            event = calendar_service.create_event(
                summary=arguments["summary"],
                start_time=start_time,
                end_time=end_time,
                description=arguments.get("description", ""),
                attendees=arguments.get("attendees", [])
            )

            if event:
                return {
                    "success": True,
                    "event": {
                        "id": event["id"],
                        "summary": event["summary"],
                        "start": event["start"],
                        "end": event["end"],
                        "html_link": event.get("html_link")
                    }
                }
            else:
                return {"success": False, "error": "Failed to create calendar event"}

        except Exception as e:
            return {"error": f"Error scheduling meeting: {str(e)}"}

    async def _find_available_times(self, arguments: Dict, user: User) -> Dict:
        """Find available time slots"""
        try:
            calendar_service = CalendarService(user)
            free_slots = calendar_service.find_free_time(
                duration_minutes=arguments["duration_minutes"],
                days_ahead=arguments.get("days_ahead", 7)
            )

            return {"available_times": free_slots}

        except Exception as e:
            return {"error": f"Error finding available times: {str(e)}"}

    async def _create_hubspot_contact(self, arguments: Dict, user: User) -> Dict:
        """Create a new HubSpot contact"""
        try:
            hubspot_service = HubSpotService(user)
            contact = await hubspot_service.create_contact(arguments)

            if contact:
                return {
                    "success": True,
                    "contact": {
                        "id": contact["id"],
                        "email": contact["email"],
                        "name": f"{contact.get('firstname', '')} {contact.get('lastname', '')}".strip(),
                        "company": contact.get("company")
                    }
                }
            else:
                return {"success": False, "error": "Failed to create contact"}

        except Exception as e:
            return {"error": f"Error creating contact: {str(e)}"}

    async def _add_contact_note(self, arguments: Dict, user: User) -> Dict:
        """Add a note to a HubSpot contact"""
        try:
            hubspot_service = HubSpotService(user)

            # Find contact by email
            contact = await hubspot_service.get_contact_by_email(arguments["contact_email"])
            if not contact:
                return {"error": "Contact not found"}

            success = await hubspot_service.add_note_to_contact(
                contact["id"],
                arguments["note"]
            )

            if success:
                return {"success": True, "message": f"Note added to {arguments['contact_email']}"}
            else:
                return {"success": False, "error": "Failed to add note"}

        except Exception as e:
            return {"error": f"Error adding note: {str(e)}"}

    async def _create_task(self, arguments: Dict, user: User, db: AsyncSession) -> Dict:
        """Create a task"""
        try:
            task = Task(
                user_id=user.id,
                description=arguments["description"],
                task_type=arguments["task_type"],
                context=arguments.get("context"),
                due_date=datetime.fromisoformat(arguments["due_date"]) if arguments.get("due_date") else None
            )

            db.add(task)
            await db.commit()

            return {
                "success": True,
                "task": {
                    "id": str(task.id),
                    "description": task.description,
                    "status": task.status
                }
            }

        except Exception as e:
            return {"error": f"Error creating task: {str(e)}"}

    async def process_message(
        self,
        message: str,
        user: User,
        db: AsyncSession,
        conversation_history: List[Dict] = None
    ) -> Dict:
        """Process a user message and return AI response with tool calls"""
        try:
            # Get relevant context using RAG
            context = await self.embedding_service.get_context_for_query(
                db, message, str(user.id)
            )

            # Get ongoing instructions
            from sqlalchemy import select
            result = await db.execute(
                select(OngoingInstruction).where(
                    OngoingInstruction.user_id == user.id,
                    OngoingInstruction.is_active == True
                )
            )
            ongoing_instructions = result.scalars().all()

            # Build system message
            system_message = f"""
You are an AI assistant for financial advisors. You have access to the user's emails, calendar, and HubSpot CRM data.

CONTEXT FROM USER'S DATA:
{context}

ONGOING INSTRUCTIONS:
{chr(10).join([inst.instruction for inst in ongoing_instructions]) if ongoing_instructions else "None"}

Use the available tools to help the user with their requests. When searching for information, use the search tools. When taking actions like sending emails or scheduling meetings, use the appropriate action tools.

Be helpful, professional, and make sure to use the context from the user's data to provide accurate and relevant responses.
"""

            # Prepare messages
            messages = [{"role": "system", "content": system_message}]

            if conversation_history:
                messages.extend(conversation_history)

            messages.append({"role": "user", "content": message})

            # Call OpenAI with tools
            response = openai.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=messages,
                tools=self.get_tools_definition(),
                tool_choice="auto"
            )

            assistant_message = response.choices[0].message
            tool_calls = assistant_message.tool_calls

            # Execute tool calls if any
            tool_results = []
            if tool_calls:
                for tool_call in tool_calls:
                    result = await self.execute_tool_call(tool_call, user, db)
                    tool_results.append({
                        "tool_call_id": tool_call.id,
                        "result": result
                    })

            return {
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    } for tc in tool_calls
                ] if tool_calls else None,
                "tool_results": tool_results
            }

        except Exception as e:
            return {
                "content": f"I apologize, but I encountered an error: {str(e)}",
                "tool_calls": None,
                "tool_results": None
            }