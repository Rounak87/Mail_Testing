"""Main Email Retriever Application - OAuth2 & IMAP Support"""

import sys
from getpass import getpass
from oauth_handler import GoogleOAuthHandler
from gmail_api_handler import GmailAPIHandler
from imap_tools import MailBox


def print_banner():
    """Print application banner"""
    print("=" * 80)
    print("📧 GMAIL RETRIEVER - OAuth2 & IMAP Support")
    print("=" * 80)


def get_auth_choice():
    """Ask user which authentication method to use"""
    print("\n🔐 Authentication Methods:")
    print("  1. OAuth2 (Recommended for Gmail - no password needed)")
    print("  2. Password/App Password (For other providers or Gmail app password)")
    
    choice = input("\nChoose authentication method [1/2]: ").strip()
    
    if choice == '1':
        return 'oauth'
    elif choice == '2':
        return 'password'
    else:
        print("❌ Invalid choice. Using OAuth2 by default.")
        return 'oauth'


def oauth_flow():
    """Handle OAuth2 authentication and email retrieval"""
    try:
        print("\n🌐 Starting OAuth2 flow...")
        
        oauth = GoogleOAuthHandler(
            credentials_file='credentials.json',
            token_file='token.json'
        )
        
        creds = oauth.authenticate()
        
        print("\n👤 Getting user information...")
        user_info = oauth.get_user_info()
        
        print(f"\n✅ Logged in as:")
        print(f"   Name: {user_info.get('name', 'N/A')}")
        print(f"   Email: {user_info.get('email', 'N/A')}")
        
        gmail = GmailAPIHandler(creds)
        
        profile = gmail.get_profile()
        if profile:
            print(f"   Total Messages: {profile.get('messagesTotal', 'N/A')}")
            print(f"   Total Threads: {profile.get('threadsTotal', 'N/A')}")
        
        try:
            num_emails = int(input("\n📬 How many emails to retrieve? [default: 10]: ").strip() or "10")
        except ValueError:
            num_emails = 10
        
        search_query = input("🔍 Search query (press Enter for all emails): ").strip()
        
        if search_query:
            messages = gmail.search_messages(query=search_query, max_results=num_emails)
        else:
            messages = gmail.list_messages(max_results=num_emails)
        
        if messages:
            print(f"\n📨 Retrieved {len(messages)} email(s)")
            print("=" * 80)
            
            for idx, msg in enumerate(messages, 1):
                print(f"\n📧 Email #{idx}")
                print(f"From: {msg['from']}")
                print(f"To: {msg['to']}")
                print(f"Subject: {msg['subject']}")
                print(f"Date: {msg['date']}")
                print(f"Labels: {', '.join(msg['labels'])}")
                
                body_preview = msg['body'][:200] if msg['body'] else msg['snippet'][:200]
                print(f"Preview: {body_preview}...")
                
                print("-" * 80)
        else:
            print("\n📭 No emails found.")
        
        again = input("\n🔄 Search again? [y/N]: ").strip().lower()
        if again == 'y':
            oauth_flow()
        
    except FileNotFoundError as e:
        print(f"\n{e}")
        print("\n💡 Setup Instructions:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project or select existing")
        print("3. Enable Gmail API")
        print("4. Create OAuth 2.0 Client ID (Desktop app)")
        print("5. Download credentials and save as 'credentials.json'")
        sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def password_flow():
    """Handle password-based IMAP authentication"""
    try:
        email_address = input("\n📧 Enter your email address: ").strip()
        
        imap_servers = {
            'gmail.com': 'imap.gmail.com',
            'outlook.com': 'imap-mail.outlook.com',
            'hotmail.com': 'imap-mail.outlook.com',
            'yahoo.com': 'imap.mail.yahoo.com',
            'icloud.com': 'imap.mail.me.com',
        }
        
        domain = email_address.split('@')[-1] if '@' in email_address else ''
        default_server = imap_servers.get(domain, '')
        
        if default_server:
            use_default = input(f"Use detected IMAP server ({default_server})? [Y/n]: ").strip().lower()
            if use_default in ['', 'y', 'yes']:
                imap_server = default_server
            else:
                imap_server = input("Enter IMAP server address: ").strip()
        else:
            imap_server = input("Enter IMAP server address (e.g., imap.gmail.com): ").strip()
        
        password = getpass("🔑 Enter your password (or app password): ")
        
        try:
            num_emails = int(input("📬 How many emails to retrieve? [default: 10]: ").strip() or "10")
        except ValueError:
            num_emails = 10
        
        print(f"\n📧 Connecting to {imap_server}...")
        
        with MailBox(imap_server).login(email_address, password) as mailbox:
            print(f"✅ Connected as {email_address}\n")
            
            mailbox.folder.set('INBOX')
            
            emails = list(mailbox.fetch(limit=num_emails, reverse=True))
            
            if not emails:
                print("📭 No emails found.")
                return
            
            print(f"📨 Retrieved {len(emails)} email(s)")
            print("=" * 80)
            
            for idx, msg in enumerate(emails, 1):
                print(f"\n📧 Email #{idx}")
                print(f"From: {msg.from_}")
                print(f"To: {', '.join(msg.to)}")
                print(f"Subject: {msg.subject}")
                print(f"Date: {msg.date}")
                print(f"Size: {len(msg.text or '')} characters")
                
                body_preview = (
                    msg.text[:200] if msg.text 
                    else msg.html[:200] if msg.html 
                    else "No content"
                )
                print(f"Preview: {body_preview}...")
                
                if msg.attachments:
                    print(f"📎 Attachments: {len(msg.attachments)}")
                    for att in msg.attachments:
                        print(f"  - {att.filename} ({att.size} bytes)")
                
                print("-" * 80)
    
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        
        if 'AUTHENTICATIONFAILED' in str(e):
            print("\n⚠️  Gmail Authentication Failed!")
            print("For Gmail, you need an App Password:")
            print("1. Enable 2-Factor Authentication on your Google account")
            print("2. Go to https://myaccount.google.com/apppasswords")
            print("3. Generate an app password")
            print("4. Use that password instead of your regular password")
            print("\n💡 Or use OAuth2 method (option 1) - no password needed!")
        
        sys.exit(1)


def main():
    """Main application entry point"""
    print_banner()
    
    auth_method = get_auth_choice()
    
    if auth_method == 'oauth':
        oauth_flow()
    else:
        password_flow()
    
    print("\n✅ Done! Thank you for using Gmail Retriever.")


if __name__ == "__main__":
    main()
