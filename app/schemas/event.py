from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from typing import List, Literal, Optional


class EventCreate(BaseModel):
    """Schema for creating a new event."""
    title: str = Field(..., min_length=1, max_length=200)
    window_start: datetime
    window_end: datetime
    event_type: Optional[Literal["food", "coffee", "movies", "sports", "bowling", "arcade"]] = None


class EventResponse(BaseModel):
    """Schema for event response."""
    id: UUID
    slug: str
    title: str
    window_start: datetime
    window_end: datetime
    status: str
    created_at: datetime
    event_type: Optional[str] = None
    
    class Config:
        from_attributes = True


class EventCreateResponse(EventResponse):
    """Create response: the only place the secret host_token is ever returned."""
    host_token: str


class FinalizeRequest(BaseModel):
    """Host locks in the final plan."""
    start: datetime
    end: datetime
    venue_name: Optional[str] = Field(None, max_length=300)
    venue_address: Optional[str] = Field(None, max_length=500)
    venue_maps_url: Optional[str] = Field(None, max_length=1000)


class ParticipantBasic(BaseModel):
    """Basic participant info for event detail response."""
    id: UUID
    name: str
    location_name: str
    is_host: bool
    declined: bool = False
    
    class Config:
        from_attributes = True


class EventDetailResponse(BaseModel):
    """Extended event response with participants."""
    id: UUID
    slug: str
    title: str
    window_start: datetime
    window_end: datetime
    status: str
    created_at: datetime
    event_type: Optional[str] = None
    participants: List[ParticipantBasic] = []
    final_start: Optional[datetime] = None
    final_end: Optional[datetime] = None
    final_venue_name: Optional[str] = None
    final_venue_address: Optional[str] = None
    final_venue_maps_url: Optional[str] = None
    
    class Config:
        from_attributes = True
