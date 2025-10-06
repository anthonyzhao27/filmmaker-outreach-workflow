import requests
import os
from dotenv import load_dotenv

load_dotenv()

NOTION_API_KEY = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

def get_from_notion(filter_property=None, filter_value=None, filter_type="equals") -> list:
    """
    Retrieve filmmaker records from Notion database.
    
    Args:
        filter_property (str): The property name to filter by (e.g., "Name", "Email", "City")
        filter_value (str): The value to filter by
        filter_type (str): The type of filter ("equals", "contains", "starts_with", "ends_with")
    
    Returns:
        list: List of matching records from Notion
    """
    
    # Base URL for querying the database
    url = f"https://api.notion.com/v1/databases/{NOTION_DATABASE_ID}/query"
    
    # Build filter based on property type
    filter_obj = None
    if filter_property and filter_value:
        # Determine the filter structure based on property type
        if filter_property in ["Name", "Notes"]:
            # Text properties
            filter_obj = {
                "property": filter_property,
                "rich_text": {
                    filter_type: filter_value
                }
            }
        elif filter_property == "Email":
            # Email property
            filter_obj = {
                "property": filter_property,
                "email": {
                    filter_type: filter_value
                }
            }
        elif filter_property == "Website":
            # URL property
            filter_obj = {
                "property": filter_property,
                "url": {
                    filter_type: filter_value
                }
            }
        elif filter_property == "City":
            # Select property
            filter_obj = {
                "property": filter_property,
                "select": {
                    filter_type: filter_value
                }
            }
        elif filter_property == "Genres":
            # Multi-select property
            filter_obj = {
                "property": filter_property,
                "multi_select": {
                    "contains": filter_value
                }
            }
        elif filter_property in ["Contact Available", "Ready to Send", "Email Sent", "Meeting Booked"]:
            # Checkbox properties - convert string to boolean
            checkbox_value = _convert_to_boolean(filter_value)
            filter_obj = {
                "property": filter_property,
                "checkbox": {
                    "equals": checkbox_value
                }
            }
        elif filter_property in ["Email Sent Date", "Meeting Booked Date"]:
            # Date properties
            filter_obj = {
                "property": filter_property,
                "date": {
                    filter_type: filter_value
                }
            }
    
    # Prepare the request payload
    payload = {}
    if filter_obj:
        payload["filter"] = filter_obj
    
    # Make the API request
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {NOTION_API_KEY}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28",
        },
        json=payload,
    )
    
    if resp.status_code != 200:
        print(f"Failed to query Notion database (Status: {resp.status_code}):")
        print(f"Response: {resp.text}")
        print(f"Request payload: {payload}")
        return []
    
    results = resp.json().get("results", [])
    
    # Convert Notion results to a more usable format
    formatted_results = []
    for page in results:
        properties = page.get("properties", {})
        formatted_result = {
            "id": page.get("id"),
            "name": _extract_title(properties.get("Name", {})),
            "website": _extract_url(properties.get("Website", {})),
            "email": _extract_email(properties.get("Email", {})),
            "city": _extract_select(properties.get("City", {})),
            "genres": _extract_multi_select(properties.get("Genres", {})),
            "contact_available": _extract_checkbox(properties.get("Contact Available", {})),
            "ready_to_send": _extract_checkbox(properties.get("Ready to Send", {})),
            "notes": _extract_rich_text(properties.get("Notes", {})),
            "email_sent": _extract_checkbox(properties.get("Email Sent", {})),
            "email_sent_date": _extract_date(properties.get("Email Sent Date", {})),
            "meeting_booked": _extract_checkbox(properties.get("Meeting Booked", {})),
            "meeting_booked_date": _extract_date(properties.get("Meeting Booked Date", {}))
        }
        formatted_results.append(formatted_result)
    
    return formatted_results

def _extract_title(property_obj):
    """Extract text from title property"""
    title_array = property_obj.get("title", [])
    return title_array[0].get("text", {}).get("content", "") if title_array else ""

def _extract_rich_text(property_obj):
    """Extract text from rich_text property"""
    rich_text_array = property_obj.get("rich_text", [])
    return rich_text_array[0].get("text", {}).get("content", "") if rich_text_array else ""

def _extract_url(property_obj):
    """Extract URL from url property"""
    return property_obj.get("url", "")

def _extract_email(property_obj):
    """Extract email from email property"""
    return property_obj.get("email", "")

def _extract_select(property_obj):
    """Extract value from select property"""
    select_obj = property_obj.get("select", {})
    return select_obj.get("name", "") if select_obj else ""

def _extract_multi_select(property_obj):
    """Extract values from multi_select property"""
    multi_select_array = property_obj.get("multi_select", [])
    return [item.get("name", "") for item in multi_select_array]

def _extract_checkbox(property_obj):
    """Extract boolean from checkbox property"""
    return property_obj.get("checkbox", False)

def _extract_date(property_obj):
    """Extract date from date property"""
    date_obj = property_obj.get("date", {})
    return date_obj.get("start", "") if date_obj else ""

def _convert_to_boolean(value):
    """
    Convert various string representations to boolean for checkbox filtering.
    
    Args:
        value: String, boolean, or other value to convert
        
    Returns:
        bool: True for truthy values, False otherwise
    """
    if isinstance(value, bool):
        return value
    
    if isinstance(value, str):
        # Handle string representations
        lower_value = value.lower().strip()
        if lower_value in ["true", "1", "yes", "on", "checked"]:
            return True
        elif lower_value in ["false", "0", "no", "off", "unchecked"]:
            return False
    
    if isinstance(value, (int, float)):
        return bool(value)
    
    # Default to False for any other type
    return False