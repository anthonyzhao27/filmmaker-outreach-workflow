import os, json, base64
from datetime import datetime
from email.mime.text import MIMEText
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from langchain_community.tools.gmail.create_draft import GmailCreateDraft
from .generate_email import generate_email_body
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))
from tools.utils.state import State
from .listen_notion_email_update import listen_notion_email_update

SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",  # Drafts & send
    "https://www.googleapis.com/auth/gmail.readonly"   # Read messages
]
CREDS_FILE = "credentials.json"   # your OAuth client file (NOT a service account)
TOKEN_FILE = "token.json"         # will be created/refreshed

def get_creds():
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

def create_draft(state: State) -> State:
    to = listen_notion_email_update(state["name"])
    body = generate_email_body(state["notes"], "Anthony Zhao")
    
    # Initialize Gmail service
    creds = get_creds()
    service = build('gmail', 'v1', credentials=creds)
    
    create_draft_tool = GmailCreateDraft(api_resource=service)
    res = create_draft_tool.run({
        "to": [to],
        "subject": "Interest in Collaboration",
        "message": body
    })
    state["email_sent_date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    state["ready_to_send"] = True
    return state

#test
if __name__ == "__main__":
    state = {
        "name": "John Doe",
        "website": "https://www.john-doe.com",
        "email": "john.doe@example.com",
        "contact_available": True,
        "email_sent": False,
        "email_sent_date": "",
        "meeting_booked": False,
        "meeting_booked_date": "",
        "notes": "John Doe is a filmmaker based in New York.",
        "genres": ["Drama", "Comedy"],
        "city": "Toronto",
        "ready_to_send": False
    }
    
    print("Creating draft for:", state["name"])
    updated_state = create_draft(state)
    print("Updated state:", updated_state)
