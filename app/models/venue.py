from typing import Optional
from sqlmodel import SQLModel, Field


class Venue(SQLModel, table=True):
    """A place to meet (restaurant, cafe, cinema, sports venue ...), imported from open data."""

    __tablename__ = "venues"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=300)
    category: str = Field(index=True, max_length=30)  # restaurant | cafe | movies | sports | bowling | arcade
    subtype: Optional[str] = Field(default=None, max_length=200)  # cuisine / sport, e.g. "indian_restaurant"
    address: Optional[str] = Field(default=None, max_length=500)
    lat: float = Field(index=True)
    lng: float
    confidence: Optional[float] = None  # Overture's 0-1 score; None for OpenStreetMap-only places
    source: str = Field(max_length=20)  # overture | osm | both
