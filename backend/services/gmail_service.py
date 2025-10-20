from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64
from typing import List, Dict, Optional
from datetime import datetime
import re

from backend.models import User, EmailData
from backend.config import settings

class GmailService:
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

        self.service = build('gmail', 'v1', credentials=self.credentials)

    def get_messages(self, query: str = "", max_results: int = 100) -> List[Dict]:
        """Get Gmail messages based on query"""
        try:
            result = self.service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()

            messages = result.get('messages', [])
            return messages
        except Exception as e:
            print(f"Error fetching messages: {e}")
            return []

    def get_message_details(self, message_id: str) -> Optional[Dict]:
        """Get detailed information about a specific message"""
        try:
            message = self.service.users().messages().get(
                userId='me',
                id=message_id,
                format='full'
            ).execute()

            return self._parse_message(message)
        except Exception as e:
            print(f"Error fetching message details: {e}")
            return None

    def _parse_message(self, message: Dict) -> Dict:
        """Parse Gmail message into structured format"""
        payload = message['payload']
        headers = payload.get('headers', [])

        # Extract headers
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
        recipient = next((h['value'] for h in headers if h['name'] == 'To'), '')
        date_str = next((h['value'] for h in headers if h['name'] == 'Date'), '')

        # Parse date
        date = None
        if date_str:
            try:
                from email.utils import parsedate_to_datetime
                date = parsedate_to_datetime(date_str)
            except:
                pass

        # Extract body
        body = self._extract_body(payload)

        return {
            'id': message['id'],
            'thread_id': message['threadId'],
            'labels': message.get('labelIds', []),
            'subject': subject,
            'sender': sender,
            'recipient': recipient,
            'body': body,
            'date': date,
            'snippet': message.get('snippet', '')
        }

    def _extract_body(self, payload: Dict) -> str:
        """Extract email body from payload"""
        body = ""

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body']['data']
                    body = base64.urlsafe_b64decode(data).decode('utf-8')
                    break
                elif part['mimeType'] == 'text/html':
                    data = part['body']['data']
                    html_body = base64.urlsafe_b64decode(data).decode('utf-8')
                    # Simple HTML to text conversion
                    body = re.sub('<[^<]+?>', '', html_body)
        else:
            if payload['mimeType'] == 'text/plain':
                data = payload['body']['data']
                body = base64.urlsafe_b64decode(data).decode('utf-8')

        return body.strip()

    def send_email(self, to: str, subject: str, body: str, reply_to_message_id: str = None) -> bool:
        """Send an email"""
        try:
            message = MIMEMultipart()
            message['to'] = to
            message['subject'] = subject

            if reply_to_message_id:
                # Get original message for proper threading
                original_message = self.service.users().messages().get(
                    userId='me',
                    id=reply_to_message_id
                ).execute()

                # Extract headers for threading
                headers = original_message['payload'].get('headers', [])
                message_id = next((h['value'] for h in headers if h['name'] == 'Message-ID'), '')
                references = next((h['value'] for h in headers if h['name'] == 'References'), '')

                if message_id:
                    message['In-Reply-To'] = message_id
                    if references:
                        message['References'] = f"{references} {message_id}"
                    else:
                        message['References'] = message_id

            msg = MIMEText(body)
            message.attach(msg)

            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

            send_message = self.service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()

            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False

    def search_emails(self, query: str) -> List[Dict]:
        """Search emails by query"""
        messages = self.get_messages(query=query)
        detailed_messages = []

        for msg in messages[:20]:  # Limit to 20 for performance
            details = self.get_message_details(msg['id'])
            if details:
                detailed_messages.append(details)

        return detailed_messages

    def get_recent_emails(self, days: int = 30) -> List[Dict]:
        """Get recent emails from the last N days"""
        from datetime import datetime, timedelta

        date_filter = datetime.now() - timedelta(days=days)
        date_str = date_filter.strftime('%Y/%m/%d')

        query = f"after:{date_str}"
        return self.search_emails(query)

    def create_email_data_object(self, message_data: Dict) -> EmailData:
        """Create EmailData object from parsed message"""
        return EmailData(
            user_id=self.user.id,
            gmail_id=message_data['id'],
            subject=message_data['subject'],
            sender=message_data['sender'],
            recipient=message_data['recipient'],
            body=message_data['body'],
            thread_id=message_data['thread_id'],
            labels=message_data['labels'],
            date=message_data['date']
        )