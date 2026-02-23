from pydantic import BaseModel
from typing import Optional, List

class Location(BaseModel):
    latitude: float
    longitude: float
    city: Optional[str] = None
    state: Optional[str] = None

class HealthcareProvider(BaseModel):
    id: str
    name: str
    type: str  # doctor, hospital, lab, pharmacy, ayush
    specialty: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    rating: Optional[float] = None
    distance: Optional[float] = None
    available_slots: Optional[List[dict]] = None

class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[str] = None

class ChatSession(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    messages: List[ChatMessage] = []
    context: Optional[dict] = None