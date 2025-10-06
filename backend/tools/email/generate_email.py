from langchain_openai import ChatOpenAI
from langchain.agents import initialize_agent
from langchain_community.tools.gmail.utils import build_resource_service
from langchain_community.tools.gmail.create_draft import GmailCreateDraft
from dotenv import load_dotenv

load_dotenv()

def generate_email_body(info: str, name: str):
    """
    Generate a personalized outreach email body using filmmaker information.
    
    Args:
        info: Filmmaker information (projects, achievements, background, etc.)
        name: Sender's name for signature
    
    Returns:
        Complete email body with greeting, personalized content, and signature
    """
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)
    
    prompt = f"""
    You are writing a professional outreach email to connect with a filmmaker. Create a personalized, genuine email that:

    1. Shows you've researched their work and appreciate their craft
    2. Mentions specific projects, achievements, or aspects of their work that impressed you
    3. Explains why you want to connect (collaboration, learning, networking, etc.)
    4. Keeps it concise (around 100 words)
    5. Maintains a professional yet warm tone
    6. Avoids being overly salesy or generic, keep it human and genuine

    Filmmaker information: {info}

    Write ONLY the email body content (no subject line, no greeting/signature - those will be added separately).
    Focus on creating genuine value and showing authentic interest in their work.
    """

    res = llm.invoke(prompt)
    
    return f"Hello,\n\n{res.content}\n\nIf you're interested in collaborating, I'd love to have a quick chat with you. Please book a meeting with me whenever you're free using this link: https://calendly.com/superchess48.\n\nBest regards,\n{name}"