"""OAuth2 Authentication Handler for Google APIs"""

import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
import requests


class GoogleOAuthHandler:
    """Handles Google OAuth2 authentication and token management"""
    
    SCOPES = [
        'https://mail.google.com/',
        'openid',
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
    ]
    
    def __init__(self, credentials_file='credentials.json', token_file='token.json'):
        """Initialize the OAuth handler"""
        self.credentials_file = credentials_file
        self.token_file = token_file
        self.creds = None
    
    def authenticate(self):
        """Authenticate user and get credentials"""
        
        if os.path.exists(self.token_file):
            print("📂 Loading saved credentials...")
            self.creds = Credentials.from_authorized_user_file(self.token_file, self.SCOPES)
        
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                print("🔄 Refreshing expired access token...")
                self.creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"❌ Missing {self.credentials_file}\n\n"
                        "You need OAuth credentials from Google Cloud Console:\n"
                        "1. Go to https://console.cloud.google.com/\n"
                        "2. Create a project (or select existing one)\n"
                        "3. Enable Gmail API in 'APIs & Services'\n"
                        "4. Go to 'Credentials' → Create OAuth 2.0 Client ID\n"
                        "5. Choose 'Desktop app' as application type\n"
                        "6. Download JSON and save as 'credentials.json'\n"
                    )
                
                print("🌐 Starting OAuth flow (browser will open)...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file,
                    self.SCOPES
                )
                self.creds = flow.run_local_server(port=0)
            
            print("💾 Saving credentials...")
            with open(self.token_file, 'w') as token:
                token.write(self.creds.to_json())
        
        print("✅ Authentication successful!")
        return self.creds
    
    def get_access_token(self):
        """Get the current access token"""
        if not self.creds:
            self.authenticate()
        return self.creds.token
    
    def get_user_info(self):
        """Get authenticated user's profile information"""
        if not self.creds:
            self.authenticate()
        
        response = requests.get(
            'https://openidconnect.googleapis.com/v1/userinfo',
            headers={'Authorization': f'Bearer {self.creds.token}'}
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Failed to get user info: {response.text}")
    
    def revoke_token(self):
        """Revoke the current token (logout)"""
        if self.creds:
            requests.post(
                'https://oauth2.googleapis.com/revoke',
                params={'token': self.creds.token},
                headers={'content-type': 'application/x-www-form-urlencoded'}
            )
            
            if os.path.exists(self.token_file):
                os.remove(self.token_file)
            
            print("✅ Token revoked successfully")


if __name__ == "__main__":
    oauth = GoogleOAuthHandler()
    oauth.authenticate()
    
    user_info = oauth.get_user_info()
    print("\n👤 User Information:")
    print(f"Name: {user_info.get('name')}")
    print(f"Email: {user_info.get('email')}")
    print(f"Picture: {user_info.get('picture')}")
