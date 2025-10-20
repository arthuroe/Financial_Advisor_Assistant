from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from typing import List, Dict, Optional
from datetime import datetime, timedelta

from backend.models import User

class CalendarService:
    def __init__(self, user: User):
        self.user = user
        if not user.google_tokens:
            raise ValueError("User has no Google tokens")

        self.credentials = Credentials(
            token=user.google_tokens["token"],
            refresh_token=user.google_tokens.get("refresh_token"),
            token_uri=user.google_tokens["token_uri"],
            client_id=user.google_tokens["client_id"],
            client_secret=user.google_tokens["client_secret"],
            scopes=user.google_tokens["scopes"]
        )

        self.service = build('calendar', 'v3', credentials=self.credentials)

    def get_events(self, days_ahead: int = 30, max_results: int = 50) -> List[Dict]:
        """Get upcoming calendar events"""
        try:
            now = datetime.utcnow().isoformat() + 'Z'
            end_date = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + 'Z'

            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=now,
                timeMax=end_date,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])
            return [self._parse_event(event) for event in events]
        except Exception as e:
            print(f"Error fetching calendar events: {e}")
            return []

    def _parse_event(self, event: Dict) -> Dict:
        """Parse calendar event into structured format"""
        start = event['start'].get('dateTime', event['start'].get('date'))
        end = event['end'].get('dateTime', event['end'].get('date'))

        attendees = []
        if 'attendees' in event:
            attendees = [
                {
                    'email': attendee.get('email'),
                    'name': attendee.get('displayName'),
                    'status': attendee.get('responseStatus')
                }
                for attendee in event['attendees']
            ]

        return {
            'id': event['id'],
            'summary': event.get('summary', ''),
            'description': event.get('description', ''),
            'start': start,
            'end': end,
            'location': event.get('location', ''),
            'attendees': attendees,
            'creator': event.get('creator', {}),
            'organizer': event.get('organizer', {}),
            'status': event.get('status'),
            'html_link': event.get('htmlLink')
        }

    def create_event(self, summary: str, start_time: datetime, end_time: datetime,
                    description: str = "", location: str = "", attendees: List[str] = None) -> Optional[Dict]:
        """Create a new calendar event"""
        try:
            attendee_list = []
            if attendees:
                attendee_list = [{'email': email} for email in attendees]

            event_body = {
                'summary': summary,
                'description': description,
                'location': location,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'UTC',
                },
                'attendees': attendee_list,
                'reminders': {
                    'useDefault': True,
                },
            }

            event = self.service.events().insert(
                calendarId='primary',
                body=event_body
            ).execute()

            return self._parse_event(event)
        except Exception as e:
            print(f"Error creating calendar event: {e}")
            return None

    def find_free_time(self, duration_minutes: int, days_ahead: int = 7) -> List[Dict]:
        """Find available time slots for scheduling"""
        try:
            now = datetime.utcnow()
            end_date = now + timedelta(days=days_ahead)

            # Get busy times
            freebusy_query = {
                'timeMin': now.isoformat() + 'Z',
                'timeMax': end_date.isoformat() + 'Z',
                'items': [{'id': 'primary'}]
            }

            freebusy_result = self.service.freebusy().query(
                body=freebusy_query
            ).execute()

            busy_times = freebusy_result['calendars']['primary']['busy']

            # Find free slots (simplified algorithm)
            free_slots = []
            current_time = now.replace(minute=0, second=0, microsecond=0)

            while current_time < end_date:
                # Only suggest business hours (9 AM - 5 PM)
                if 9 <= current_time.hour < 17:
                    slot_end = current_time + timedelta(minutes=duration_minutes)

                    # Check if this slot conflicts with busy times
                    is_free = True
                    for busy in busy_times:
                        busy_start = datetime.fromisoformat(busy['start'].replace('Z', '+00:00'))
                        busy_end = datetime.fromisoformat(busy['end'].replace('Z', '+00:00'))

                        if (current_time < busy_end and slot_end > busy_start):
                            is_free = False
                            break

                    if is_free:
                        free_slots.append({
                            'start': current_time.isoformat(),
                            'end': slot_end.isoformat(),
                            'duration_minutes': duration_minutes
                        })

                current_time += timedelta(hours=1)

            return free_slots[:10]  # Return top 10 slots
        except Exception as e:
            print(f"Error finding free time: {e}")
            return []

    def search_events(self, query: str) -> List[Dict]:
        """Search calendar events by query"""
        try:
            events_result = self.service.events().list(
                calendarId='primary',
                q=query,
                maxResults=20,
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])
            return [self._parse_event(event) for event in events]
        except Exception as e:
            print(f"Error searching calendar events: {e}")
            return []