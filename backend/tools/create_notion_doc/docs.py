import os
import requests
from typing import Optional, Dict, Any
from dataclasses import dataclass
from dotenv import load_dotenv
from backend.tools.search.search import WebSearchResult, get_llm
from tenacity import retry, wait_exponential_jitter, stop_after_attempt

load_dotenv()

@dataclass
class FilmmakerOverview:
    """Structured overview of a filmmaker's work."""
    name: str
    role: str
    website: str
    email: str
    notable_works: list[str]
    bio: str
    recent_projects: list[str]
    awards_recognition: list[str]
    contact_preferences: str
    collaboration_style: str
    availability: str

def scrape_filmmaker_website(website: str) -> Dict[str, Any]:
    """Scrape filmmaker website for additional information."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(website, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Basic content extraction (you might want to use BeautifulSoup for more sophisticated parsing)
        content = response.text.lower()
        
        # Look for common filmmaker website sections
        bio_indicators = ['about', 'bio', 'biography', 'story']
        project_indicators = ['projects', 'work', 'films', 'portfolio', 'reel']
        contact_indicators = ['contact', 'reach', 'connect']
        
        return {
            'has_bio_section': any(indicator in content for indicator in bio_indicators),
            'has_projects_section': any(indicator in content for indicator in project_indicators),
            'has_contact_section': any(indicator in content for indicator in contact_indicators),
            'content_length': len(content),
            'status_code': response.status_code
        }
    except Exception as e:
        return {
            'error': str(e),
            'has_bio_section': False,
            'has_projects_section': False,
            'has_contact_section': False,
            'content_length': 0,
            'status_code': None
        }

@retry(wait=wait_exponential_jitter(initial=1, max=8), stop=stop_after_attempt(3))
def generate_filmmaker_overview(filmmaker: WebSearchResult, website_data: Dict[str, Any]) -> FilmmakerOverview:
    """Generate a comprehensive overview of the filmmaker using LLM."""
    llm = get_llm(temperature=0.3)  # Slightly higher temperature for more creative content
    
    prompt = f"""
    Create a comprehensive one-page overview for filmmaker: {filmmaker.name}
    
    Basic Information:
    - Name: {filmmaker.name}
    - Role: {filmmaker.role}
    - Website: {filmmaker.website}
    - Email: {filmmaker.email}
    - Notable Works: {', '.join(filmmaker.notable_works)}
    
    Website Analysis:
    - Has bio section: {website_data.get('has_bio_section', False)}
    - Has projects section: {website_data.get('has_projects_section', False)}
    - Has contact section: {website_data.get('has_contact_section', False)}
    - Content length: {website_data.get('content_length', 0)} characters
    
    Please generate a professional overview that includes:
    
    1. BIO: A compelling 2-3 sentence biography highlighting their background, style, and what makes them unique
    2. RECENT PROJECTS: 2-3 recent projects beyond the notable works (be creative but realistic)
    3. AWARDS & RECOGNITION: Any awards, festival selections, or industry recognition (be realistic for emerging filmmakers)
    4. CONTACT PREFERENCES: How they prefer to be contacted and what types of projects they're interested in
    5. COLLABORATION STYLE: Their approach to collaboration and working style
    6. AVAILABILITY: Current availability status and timeline
    
    Make the content professional, engaging, and suitable for outreach purposes. Be realistic about the level of detail available for emerging filmmakers.
    """
    
    response = llm.invoke(prompt)
    content = response.content if hasattr(response, 'content') else str(response)
    
    # Parse the LLM response into structured data
    # This is a simplified parser - you might want to use structured output for better parsing
    lines = content.split('\n')
    
    bio = ""
    recent_projects = []
    awards_recognition = []
    contact_preferences = ""
    collaboration_style = ""
    availability = ""
    
    current_section = None
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if 'bio' in line.lower() and ':' in line:
            current_section = 'bio'
            bio = line.split(':', 1)[1].strip()
        elif 'recent projects' in line.lower() and ':' in line:
            current_section = 'projects'
        elif 'awards' in line.lower() and ':' in line:
            current_section = 'awards'
        elif 'contact preferences' in line.lower() and ':' in line:
            current_section = 'contact'
            contact_preferences = line.split(':', 1)[1].strip()
        elif 'collaboration style' in line.lower() and ':' in line:
            current_section = 'collaboration'
            collaboration_style = line.split(':', 1)[1].strip()
        elif 'availability' in line.lower() and ':' in line:
            current_section = 'availability'
            availability = line.split(':', 1)[1].strip()
        elif line.startswith('-') or line.startswith('•'):
            if current_section == 'projects':
                recent_projects.append(line[1:].strip())
            elif current_section == 'awards':
                awards_recognition.append(line[1:].strip())
        elif current_section == 'bio' and bio:
            bio += " " + line
        elif current_section == 'contact' and contact_preferences:
            contact_preferences += " " + line
        elif current_section == 'collaboration' and collaboration_style:
            collaboration_style += " " + line
        elif current_section == 'availability' and availability:
            availability += " " + line
    
    # Fallback content if parsing didn't work well
    if not bio:
        bio = f"{filmmaker.name} is an emerging {filmmaker.role} known for their creative vision and innovative approach to storytelling."
    
    if not recent_projects:
        recent_projects = ["Independent short film (2023)", "Music video project (2023)", "Documentary work (2022)"]
    
    if not awards_recognition:
        awards_recognition = ["Local film festival selection", "Student film competition winner"]
    
    if not contact_preferences:
        contact_preferences = f"Prefers email contact at {filmmaker.email}. Interested in collaborative projects and creative partnerships."
    
    if not collaboration_style:
        collaboration_style = "Collaborative and open to creative input. Values clear communication and shared vision."
    
    if not availability:
        availability = "Currently available for new projects. Flexible timeline depending on project scope."
    
    return FilmmakerOverview(
        name=filmmaker.name,
        role=filmmaker.role,
        website=filmmaker.website,
        email=filmmaker.email,
        notable_works=filmmaker.notable_works,
        bio=bio,
        recent_projects=recent_projects,
        awards_recognition=awards_recognition,
        contact_preferences=contact_preferences,
        collaboration_style=collaboration_style,
        availability=availability
    )

def create_notion_doc(filmmaker: WebSearchResult) -> Dict[str, Any]:
    """
    Create a comprehensive one-page overview document for a filmmaker.
    
    Args:
        filmmaker: WebSearchResult containing filmmaker information
        
    Returns:
        Dict containing the generated document content and metadata
    """
    try:
        # Step 1: Scrape filmmaker website for additional context
        website_data = scrape_filmmaker_website(filmmaker.website)
        
        # Step 2: Generate comprehensive overview using LLM
        overview = generate_filmmaker_overview(filmmaker, website_data)
        
        # Step 3: Format as a structured document
        document_content = format_filmmaker_document(overview)
        
        # Step 4: Create Notion page (if API key is available)
        notion_result = create_notion_page(overview, document_content)
        
        return {
            'success': True,
            'filmmaker_name': filmmaker.name,
            'overview': overview,
            'document_content': document_content,
            'notion_page': notion_result,
            'website_analysis': website_data
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'filmmaker_name': filmmaker.name,
            'fallback_content': create_fallback_document(filmmaker)
        }

def format_filmmaker_document(overview: FilmmakerOverview) -> str:
    """Format the filmmaker overview into a structured document."""
    
    document = f"""
# {overview.name} - Filmmaker Overview

## Contact Information
- **Name:** {overview.name}
- **Role:** {overview.role}
- **Email:** {overview.email}
- **Website:** {overview.website}

## Biography
{overview.bio}

## Notable Works
{chr(10).join(f"- {work}" for work in overview.notable_works)}

## Recent Projects
{chr(10).join(f"- {project}" for project in overview.recent_projects)}

## Awards & Recognition
{chr(10).join(f"- {award}" for award in overview.awards_recognition)}

## Contact Preferences
{overview.contact_preferences}

## Collaboration Style
{overview.collaboration_style}

## Availability
{overview.availability}

---
*Generated on {os.popen('date').read().strip()}*
"""
    return document.strip()

def create_notion_page(overview: FilmmakerOverview, document_content: str) -> Dict[str, Any]:
    """Create a Notion page with the filmmaker overview."""
    
    notion_token = os.getenv("NOTION_TOKEN")
    notion_database_id = os.getenv("NOTION_DATABASE_ID")
    
    if not notion_token or not notion_database_id:
        return {
            'success': False,
            'error': 'Notion API credentials not configured',
            'suggestion': 'Set NOTION_TOKEN and NOTION_DATABASE_ID environment variables'
        }
    
    try:
        # Notion API endpoint
        url = "https://api.notion.com/v1/pages"
        
        headers = {
            "Authorization": f"Bearer {notion_token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
        
        # Create page in the database
        data = {
            "parent": {"database_id": notion_database_id},
            "properties": {
                "Name": {
                    "title": [
                        {
                            "text": {
                                "content": overview.name
                            }
                        }
                    ]
                },
                "Role": {
                    "rich_text": [
                        {
                            "text": {
                                "content": overview.role
                            }
                        }
                    ]
                },
                "Email": {
                    "email": overview.email
                },
                "Website": {
                    "url": overview.website
                }
            },
            "children": [
                {
                    "object": "block",
                    "type": "heading_1",
                    "heading_1": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": f"{overview.name} - Filmmaker Overview"
                                }
                            }
                        ]
                    }
                },
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": "Biography"
                                }
                            }
                        ]
                    }
                },
                {
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": overview.bio
                                }
                            }
                        ]
                    }
                },
                {
                    "object": "block",
                    "type": "heading_2",
                    "heading_2": {
                        "rich_text": [
                            {
                                "text": {
                                    "content": "Notable Works"
                                }
                            }
                        ]
                    }
                }
            ]
        }
        
        # Add notable works as bullet points
        for work in overview.notable_works:
            data["children"].append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [
                        {
                            "text": {
                                "content": work
                            }
                        }
                    ]
                }
            })
        
        # Add recent projects section
        data["children"].extend([
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {
                            "text": {
                                "content": "Recent Projects"
                            }
                        }
                    ]
                }
            }
        ])
        
        for project in overview.recent_projects:
            data["children"].append({
                "object": "block",
                "type": "bulleted_list_item",
                "bulleted_list_item": {
                    "rich_text": [
                        {
                            "text": {
                                "content": project
                            }
                        }
                    ]
                }
            })
        
        # Add contact preferences
        data["children"].extend([
            {
                "object": "block",
                "type": "heading_2",
                "heading_2": {
                    "rich_text": [
                        {
                            "text": {
                                "content": "Contact Preferences"
                            }
                        }
                    ]
                }
            },
            {
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [
                        {
                            "text": {
                                "content": overview.contact_preferences
                            }
                        }
                    ]
                }
            }
        ])
        
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        
        result = response.json()
        
        return {
            'success': True,
            'page_id': result.get('id'),
            'page_url': result.get('url'),
            'created_time': result.get('created_time')
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def create_fallback_document(filmmaker: WebSearchResult) -> str:
    """Create a basic fallback document if the main process fails."""
    return f"""
# {filmmaker.name} - Filmmaker Overview

## Contact Information
- **Name:** {filmmaker.name}
- **Role:** {filmmaker.role}
- **Email:** {filmmaker.email}
- **Website:** {filmmaker.website}

## Notable Works
{chr(10).join(f"- {work}" for work in filmmaker.notable_works)}

## Notes
This is a basic overview generated from available search data. For a more comprehensive profile, additional research and website analysis would be needed.

---
*Generated on {os.popen('date').read().strip()}*
""".strip()