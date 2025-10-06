from typing import TypedDict

class State(TypedDict):
    name: str
    website: str
    email: str
    email_sent: bool
    email_sent_date: str
    meeting_booked: bool
    meeting_booked_date: str
    notes: str
    genres: list[str]
    city: str
    ready_to_send: bool