import os
import json
import base64
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

# Gmail API configuration
SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",  # Drafts & send
    "https://www.googleapis.com/auth/gmail.modify"   # Read messages
]
# Use absolute paths to avoid file location issues
CREDS_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "credentials.json")
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "token.json")
CHECKPOINT_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "email_checkpoint.json")

def get_creds():
    """Get Gmail API credentials with read and compose scopes."""
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
        # If scopes changed since the token was issued, creds.valid will be False with no refresh token.
        if creds and creds.scopes and set(SCOPES) - set(creds.scopes):
            # discard and re-auth to upgrade scopes
            creds = None
            os.remove(TOKEN_FILE)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return creds

def get_last_checkpoint():
    """Get the last processed email timestamp from checkpoint file."""
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, 'r') as f:
                data = json.load(f)
                return datetime.fromisoformat(data.get('last_checkpoint', '1970-01-01T00:00:00+00:00'))
        except (json.JSONDecodeError, ValueError):
            pass
    return datetime(1970, 1, 1, tzinfo=timezone.utc)

def save_checkpoint(timestamp):
    """Save the last processed email timestamp to checkpoint file."""
    checkpoint_data = {
        'last_checkpoint': timestamp.isoformat(),
        'updated_at': datetime.now(timezone.utc).isoformat()
    }
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump(checkpoint_data, f)

def parse_email_message(message_data):
    """Parse Gmail message data to extract headers and content."""
    headers = {}
    for header in message_data.get('payload', {}).get('headers', []):
        headers[header['name'].lower()] = header['value']
    
    return {
        'id': message_data['id'],
        'thread_id': message_data['threadId'],
        'subject': headers.get('subject', ''),
        'to': headers.get('to', ''),
        'from': headers.get('from', ''),
        'date': headers.get('date', ''),
        'snippet': message_data.get('snippet', '')
    }


def poll_sent_mailbox(target_email: str):
    """
    Poll Gmail every 10 seconds to fetch messages with the SENT label that are 
    newer than the last checkpoint and contain the specified email address in the To: header.
    
    Args:
        target_email (str): The email address to look for in sent messages
    """
    print(f"🚀 Starting Gmail sent mailbox polling for: {target_email}")
    
    # Validate email parameter
    if not target_email or '@' not in target_email:
        print("❌ Invalid email address provided")
        return
    
    try:
        # Get Gmail service
        creds = get_creds()
        service = build('gmail', 'v1', credentials=creds)
        print("✅ Gmail service initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize Gmail service: {e}")
        return
    
    while True:
        try:
            # Get last checkpoint timestamp
            last_checkpoint = get_last_checkpoint()
            print(f"🔍 Checking for emails sent after {last_checkpoint.isoformat()}")
            
            # Query for sent messages newer than last checkpoint
            # Convert to Unix timestamp for Gmail API
            unix_timestamp = int(last_checkpoint.timestamp())
            query = f'label:sent after:{unix_timestamp}'
            
            # Search for messages
            print(f"🔍 Executing Gmail query: {query}")
            results = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=50
            ).execute()
            
            messages = results.get('messages', [])
            print(f"📬 Found {len(messages)} sent messages to process")
            
            latest_timestamp = last_checkpoint
            
            for message in messages:
                try:
                    # Get full message details
                    msg = service.users().messages().get(
                        userId='me',
                        id=message['id'],
                        format='full'
                    ).execute()
                    
                    # Parse message
                    parsed_msg = parse_email_message(msg)
                    
                    # Check if To field contains the target email address
                    to_field = parsed_msg.get('to', '')
                    if to_field:
                        to_addresses = [addr.strip() for addr in to_field.split(',')]
                        matching_emails = [addr for addr in to_addresses if addr.lower() == target_email.lower()]
                    else:
                        matching_emails = []
                    
                    if matching_emails:
                        print(f"📧 Found sent email to {target_email}: {parsed_msg['subject']}")
                        print(f"   Subject: {parsed_msg['subject']}")
                        print(f"   Date: {parsed_msg['date']}")
                        print(f"   Snippet: {parsed_msg['snippet']}")
                    
                    # Update latest timestamp
                    if parsed_msg['date']:
                        try:
                            # Parse Gmail date format
                            from email.utils import parsedate_to_datetime
                            msg_date = parsedate_to_datetime(parsed_msg['date'])
                            if msg_date > latest_timestamp:
                                latest_timestamp = msg_date
                        except:
                            pass
                            
                except HttpError as e:
                    print(f"❌ Error processing message {message['id']}: {e}")
                    continue
            
            # Update checkpoint if we processed any messages
            if latest_timestamp > last_checkpoint:
                save_checkpoint(latest_timestamp)
                print(f"💾 Updated checkpoint to {latest_timestamp.isoformat()}")
            
            # Wait 10 seconds before next poll
            print("⏳ Waiting 10 seconds before next poll...")
            time.sleep(10)
            
        except HttpError as e:
            print(f"❌ Gmail API error: {e}")
            print(f"   Error details: {e.error_details if hasattr(e, 'error_details') else 'No details'}")
            print(f"   Status code: {e.resp.status if hasattr(e, 'resp') else 'Unknown'}")
            time.sleep(30)  # Wait longer on API errors
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            time.sleep(30)  # Wait longer on unexpected errors

if __name__ == "__main__":
    # Example usage - replace with actual email address
    test_email = "superchess48@gmail.com"
    poll_sent_mailbox(test_email)