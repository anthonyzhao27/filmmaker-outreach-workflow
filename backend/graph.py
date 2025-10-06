from langgraph.graph import StateGraph, START, END
from tools.utils.state import State

from tools.email.draft_email import create_draft
from tools.search.search import run_web_search

# Create the LangGraph workflow
filmmaker_graph = StateGraph(State)

# Add nodes
filmmaker_graph.add_node("search", run_web_search)
filmmaker_graph.add_node("draft_email", create_draft)

# Add edges
filmmaker_graph.add_edge(START, "search")
filmmaker_graph.add_edge("search", "draft_email")
filmmaker_graph.add_edge("draft_email", END)

# Compile the graph
graph = filmmaker_graph.compile()

# Run the workflow
graph.invoke({
    "city": "Toronto",  # or whatever city you want to search
    "name": "",
    "website": "",
    "email": "",
    "email_sent": False,
    "email_sent_date": "",
    "meeting_booked": False,
    "meeting_booked_date": "",
    "notes": "",
    "genres": [],
    "ready_to_send": False
})