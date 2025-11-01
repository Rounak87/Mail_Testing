"""Gmail API Handler for email operations"""

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import base64
from email.mime.text import MIMEText
from datetime import datetime


class GmailAPIHandler:
    """Handles Gmail operations using Google's Gmail REST API"""
    
    def __init__(self, credentials):
        """Initialize Gmail API handler"""
        self.credentials = credentials
        self.service = build('gmail', 'v1', credentials=credentials, cache_discovery=False)
    
    def get_profile(self):
        """Get the user's Gmail profile information"""
        try:
            profile = self.service.users().getProfile(userId='me').execute()
            return profile
        except HttpError as error:
            print(f'❌ Error getting profile: {error}')
            return None
    
    def list_messages(self, max_results=10, query=''):
        """List messages from inbox"""
        try:
            print(f"📧 Fetching {max_results} messages...")
            results = self.service.users().messages().list(
                userId='me',
                maxResults=max_results,
                q=query
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                print('📭 No messages found.')
                return []
            
            detailed_messages = []
            for msg in messages:
                msg_detail = self.service.users().messages().get(
                    userId='me',
                    id=msg['id'],
                    format='full'
                ).execute()
                
                parsed = self._parse_message(msg_detail)
                detailed_messages.append(parsed)
            
            return detailed_messages
            
        except HttpError as error:
            print(f'❌ Error fetching messages: {error}')
            return []
    
    def _parse_message(self, message):
        """Parse a Gmail API message object into a readable format"""
        
        msg_id = message.get('id')
        thread_id = message.get('threadId')
        snippet = message.get('snippet', '')
        labels = message.get('labelIds', [])
        
        headers = message.get('payload', {}).get('headers', [])
        
        def get_header(name):
            for header in headers:
                if header['name'].lower() == name.lower():
                    return header['value']
            return ''
        
        subject = get_header('Subject')
        from_email = get_header('From')
        to_email = get_header('To')
        date = get_header('Date')
        
        body = self._get_body(message.get('payload', {}))
        
        return {
            'id': msg_id,
            'thread_id': thread_id,
            'subject': subject,
            'from': from_email,
            'to': to_email,
            'date': date,
            'snippet': snippet,
            'body': body,
            'labels': labels
        }
    
    def _get_body(self, payload):
        """Extract email body from message payload"""
        
        if 'parts' in payload:
            parts = payload['parts']
            
            for part in parts:
                mime_type = part.get('mimeType', '')
                
                if mime_type == 'text/plain':
                    data = part.get('body', {}).get('data', '')
                    if data:
                        return self._decode_base64(data)
                
                if 'parts' in part:
                    body = self._get_body(part)
                    if body:
                        return body
            
            for part in parts:
                if part.get('mimeType') == 'text/html':
                    data = part.get('body', {}).get('data', '')
                    if data:
                        return self._decode_base64(data)
        else:
            data = payload.get('body', {}).get('data', '')
            if data:
                return self._decode_base64(data)
        
        return ''
    
    def _decode_base64(self, data):
        """Decode base64url encoded string"""
        try:
            decoded_bytes = base64.urlsafe_b64decode(data)
            return decoded_bytes.decode('utf-8')
        except Exception as e:
            print(f"⚠️ Error decoding base64: {e}")
            return ''
    
    def search_messages(self, query, max_results=10):
        """Search messages using Gmail search syntax"""
        print(f"🔍 Searching: {query}")
        return self.list_messages(max_results=max_results, query=query)


if __name__ == "__main__":
    from oauth_handler import GoogleOAuthHandler
    
    oauth = GoogleOAuthHandler()
    creds = oauth.authenticate()
    
    gmail = GmailAPIHandler(creds)
    
    profile = gmail.get_profile()
    print(f"\n📧 Email: {profile.get('emailAddress')}")
    print(f"📬 Total messages: {profile.get('messagesTotal')}")
    
    messages = gmail.list_messages(max_results=5)
    
    print(f"\n📨 Recent emails:")
    print("=" * 80)
    for idx, msg in enumerate(messages, 1):
        print(f"\n#{idx}")
        print(f"From: {msg['from']}")
        print(f"Subject: {msg['subject']}")
        print(f"Date: {msg['date']}")
        print(f"Preview: {msg['snippet'][:100]}...")
        print("-" * 80)
