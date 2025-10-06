import requests
import os
from dotenv import load_dotenv

load_dotenv()

NOTION_API_KEY = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

def post_to_notion(result) -> str:
    """
    Upload a filmmaker record to Notion.
    If no valid email is found, leave the email field blank for later update.
    """

    payload = {
        "parent": { "database_id": NOTION_DATABASE_ID },
        "properties": {
            "Name": {
                "title": [{"text": {"content": result.get("name", "Unknown")}}]
            },
            "Website": {
                "url": result.get("website", "")
            },
            "Email": {
                "email": result.get("email", "") if result.get("email", "").lower() != "contact via website" else None
            },
            "City": {
                "select": {"name": str(result.get("city", "Toronto"))}
            },
            "Genres": {
                "multi_select": [{"name": g} for g in result.get("genres", [])]
            },
            "Contact Available": {
                "checkbox": result.get("contact_available", result.get("email", "").lower() != "contact via website")
            },
            "Ready to Send": {
                "checkbox": result.get("ready_to_send", False)
            },
            "Notes": {
                "rich_text": [{"text": {"content": result.get("notes", "")}}]
            },
            "Email Sent": {
                "checkbox": result.get("email_sent", False)
            },
            "Email Sent Date": {
                "date": {"start": result.get("email_sent_date")} if result.get("email_sent_date") else None
            },
            "Meeting Booked": {
                "checkbox": result.get("meeting_booked", False)
            },
            "Meeting Booked Date": {
                "date": {"start": result.get("meeting_booked_date")} if result.get("meeting_booked_date") else None
            }

        }
    }

    resp = requests.post(
        "https://api.notion.com/v1/pages",
        headers={
            "Authorization": f"Bearer {NOTION_API_KEY}",
            "Content-Type": "application/json",
            "Notion-Version": "2025-09-03",
        },
        json=payload,
    )

    if resp.status_code != 200:
        print("Failed to create page in Notion:", resp.text)
    else:
        print("Notion entry created:", resp.json()["id"])
        return resp.json()["id"]

#test
if __name__ == "__main__":
    result = {
        "name": "John Doe",
        "website": "https://www.johndoe.com",
        "email": "john.doe@example.com",
        "email_sent": False,
        "email_sent_date": "2021-01-01",
        "meeting_booked": False,
        "meeting_booked_date": "2021-01-01",
        "notes": "This is a test note",
        "genres": ["Action", "Adventure"],
        "city": "New York",
        "ready_to_send": False,
    }
    post_to_notion(result)