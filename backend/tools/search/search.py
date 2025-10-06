from langchain_perplexity import ChatPerplexity
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import List, Optional
from ..utils.state import State
from ..utils.notion_endpoints.post_to_notion import post_to_notion

load_dotenv()

class WebSearchResult(BaseModel):
    """Single filmmaker search result."""

    name: str = Field(description="The full name of the filmmaker")
    role: str = Field(description="The role of the filmmaker")
    website: str = Field(description="The website or portfolio link of the filmmaker")
    email: str = Field(description="The best available contact information (email preferred, otherwise LinkedIn/Instagram) of the filmmaker")
    notable_works: List[str] = Field(description="A list of notable works of the filmmaker")


class WebSearchResults(BaseModel):
    """Structured container for a list of filmmaker results."""

    results: List[WebSearchResult]


def get_llm(
    model: Optional[str] = None,
    temperature: float = 0.0,
    api_key: Optional[str] = None,
) -> ChatPerplexity:
    """Get a configured ChatPerplexity LLM instance."""
    api_key = api_key or os.getenv("PERPLEXITY_KEY")
    return ChatPerplexity(api_key=api_key, model="sonar", temperature=temperature)

def run_web_search(state: State) -> State:
    """Run a web search to find filmmakers, returning structured results.

    Args:
        state: The current state containing city and other parameters.
    """
    city = state.get("city", "Toronto")
    count = 1  # You can add this to state if needed
    model = None  # You can add this to state if needed
    
    llm = get_llm(model=model, temperature=0)

    prompt = (
        f"Use web search to find {count} emerging indie filmmakers based in {city} that have produced works within the last 2 years.\n"
        "For each filmmaker, provide: \n"
        "- Full name\n"
        "- Role\n"
        "- Website or portfolio link\n"
        "- Email address\n\n"
        "- Notable works (1-3 titles)\n\n"
        "Requirements:\n"
        "- Only return individuals (not festivals, schools, or companies).\n"
        "- Use your knowledge to provide realistic filmmaker information.\n"
        "- If you don't have specific email information, set email to 'Contact via website'.\n"
        "- Return the final answer directly."
    )
    # Use structured output to get proper WebSearchResults
    llm_structured = llm.with_structured_output(WebSearchResults)
    search_results = llm_structured.invoke(prompt)
    print(f"Found {len(search_results.results)} filmmakers")
    
    all_filmmakers = []
    for r in search_results.results:  # ✅ Correct: iterate over results.results
        r_data = {
            "name": r.name,
            "website": r.website,
            "email": r.email,
            "city": city,  # ✅ Use the city parameter
            "genres": [],  # Could be extracted from notable_works or role
            "notes": f"Role: {r.role}\nNotable Works: {', '.join(r.notable_works)}",
            "email_sent": False,
            "email_sent_date": "",
            "meeting_booked_date": "",
            "meeting_booked": False,
            "ready_to_send": False,
        }
        print(r_data)
        all_filmmakers.append(r_data)
        post_to_notion(r_data)
    
    # Update the state with the first filmmaker found
    if all_filmmakers:
        filmmaker = all_filmmakers[0]
        # Update state with the filmmaker data
        updated_state = state.copy()
        updated_state.update(filmmaker)
        return updated_state
    else:
        return state
    
