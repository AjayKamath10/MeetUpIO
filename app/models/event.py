from datetime import datetime
from uuid import UUID, uuid4
from sqlmodel import SQLModel, Field, Index
from typing import Optional


class Event(SQLModel, table=True):
    """Event model representing a social planning event."""
    
    __tablename__ = "events"
    
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    slug: str = Field(unique=True, index=True, max_length=50)
    title: str = Field(max_length=200)
    window_start: datetime
    window_end: datetime
    status: str = Field(default="PLANNING", max_length=50)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    event_type: Optional[str] = Field(default=None, max_length=30)
    # Host-confirmed final plan (all nullable)
    host_token: Optional[str] = Field(default=None, max_length=64)
    final_start: Optional[datetime] = Field(default=None)
    final_end: Optional[datetime] = Field(default=None)
    final_venue_name: Optional[str] = Field(default=None, max_length=300)
    final_venue_address: Optional[str] = Field(default=None, max_length=500)
    final_venue_maps_url: Optional[str] = Field(default=None, max_length=1000)
    
    __table_args__ = (
        Index("ix_event_slug", "slug"),
    )
