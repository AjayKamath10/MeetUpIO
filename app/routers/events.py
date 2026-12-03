import secrets
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select
from uuid import uuid4
from datetime import timezone
from typing import List

from app.core.db import get_session
from app.core.config import settings
from app.models.event import Event
from app.models.participant import Participant
from app.models.availability import Availability
from app.models.location import Location
from app.schemas.event import EventCreate, EventResponse, EventCreateResponse, EventDetailResponse, FinalizeRequest, ParticipantBasic
from app.schemas.participant import ParticipantCreate, ParticipantResponse, DeclineCreate
from app.schemas.results import ResultsResponse, SuggestedTime, SuggestedLocation, VenueRecommendation
from app.services.algorithm_service import calculate_centroid, find_overlap, find_top_windows
from app.services.places_service import fetch_venue_recommendations
from app.services.venue_service import find_nearby_venues, categories_for_event, nearest_area_label

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/", response_model=EventCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    session: AsyncSession = Depends(get_session)
):
    """
    Create a new event with a unique shareable slug.
    
    The slug is a short, URL-friendly identifier that can be shared via WhatsApp, etc.
    """
    # Generate a unique 8-character slug
    slug = uuid4().hex[:8]
    
    # Convert timezone-aware datetimes to naive UTC for database
    window_start = event_data.window_start.replace(tzinfo=None) if event_data.window_start.tzinfo else event_data.window_start
    window_end = event_data.window_end.replace(tzinfo=None) if event_data.window_end.tzinfo else event_data.window_end
    
    # Create event
    event = Event(
        slug=slug,
        title=event_data.title,
        window_start=window_start,
        window_end=window_end,
        event_type=event_data.event_type,
        host_token=secrets.token_urlsafe(24),
    )
    
    session.add(event)
    await session.commit()
    await session.refresh(event)
    
    return event


@router.get("/{slug}", response_model=EventDetailResponse)
async def get_event(
    slug: str,
    session: AsyncSession = Depends(get_session)
):
    """
    Retrieve event details including all participants.
    """
    # Find event by slug
    result = await session.execute(
        select(Event).where(Event.slug == slug)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with slug '{slug}' not found"
        )
    
    # Get participants
    participants_result = await session.execute(
        select(Participant).where(Participant.event_id == event.id)
    )
    participants = participants_result.scalars().all()
    
    # Build response
    return EventDetailResponse(
        id=event.id,
        slug=event.slug,
        title=event.title,
        window_start=event.window_start,
        window_end=event.window_end,
        status=event.status,
        created_at=event.created_at,
        event_type=event.event_type,
        final_start=event.final_start,
        final_end=event.final_end,
        final_venue_name=event.final_venue_name,
        final_venue_address=event.final_venue_address,
        final_venue_maps_url=event.final_venue_maps_url,
        participants=[
            ParticipantBasic(
                id=p.id,
                name=p.name,
                location_name=p.location_name,
                is_host=p.is_host,
                declined=p.declined
            )
            for p in participants
        ]
    )


async def _get_host_event(
    slug: str, host_token: Optional[str], session: AsyncSession
) -> Event:
    """Load the event and verify the host token (404 if missing, 403 if wrong)."""
    result = await session.execute(select(Event).where(Event.slug == slug))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with slug '{slug}' not found"
        )
    if (
        not host_token
        or not event.host_token
        or not secrets.compare_digest(host_token.encode(), event.host_token.encode())
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the host can do this"
        )
    return event


async def _event_detail(event: Event, session: AsyncSession) -> EventDetailResponse:
    return await get_event(event.slug, session)


@router.post("/{slug}/finalize", response_model=EventDetailResponse)
async def finalize_event(
    slug: str,
    body: FinalizeRequest,
    x_host_token: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
):
    """Host locks in the final time and venue."""
    event = await _get_host_event(slug, x_host_token, session)

    start = body.start.replace(tzinfo=None) if body.start.tzinfo is None else body.start.astimezone(timezone.utc).replace(tzinfo=None)
    end = body.end.replace(tzinfo=None) if body.end.tzinfo is None else body.end.astimezone(timezone.utc).replace(tzinfo=None)
    if end <= start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end must be after start"
        )

    event.final_start = start
    event.final_end = end
    event.final_venue_name = body.venue_name
    event.final_venue_address = body.venue_address
    event.final_venue_maps_url = body.venue_maps_url
    event.status = "CONFIRMED"
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return await _event_detail(event, session)


@router.post("/{slug}/reopen", response_model=EventDetailResponse)
async def reopen_event(
    slug: str,
    x_host_token: Optional[str] = Header(None),
    session: AsyncSession = Depends(get_session)
):
    """Host clears the final plan and reopens planning."""
    event = await _get_host_event(slug, x_host_token, session)
    event.final_start = None
    event.final_end = None
    event.final_venue_name = None
    event.final_venue_address = None
    event.final_venue_maps_url = None
    event.status = "PLANNING"
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return await _event_detail(event, session)


@router.post("/{slug}/join", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
async def join_event(
    slug: str,
    participant_data: ParticipantCreate,
    session: AsyncSession = Depends(get_session)
):
    """
    Add a participant to an event.
    
    This endpoint:
    1. Geocodes the participant's location
    2. Saves the participant
    3. Saves their availability time slots
    """
    # Find event
    result = await session.execute(
        select(Event).where(Event.slug == slug)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with slug '{slug}' not found"
        )
    
    # Resolve coordinates from Location table; fall back to Bengaluru centre
    DEFAULT_LAT, DEFAULT_LNG = 12.9716, 77.5946
    # Prefer the id picked in the dropdown; fall back to matching the name. The UI
    # shows "Area, City", so only the part before the first comma is the area name.
    loc = None
    if participant_data.location_id is not None:
        loc = await session.get(Location, participant_data.location_id)
    if loc is None:
        area_name = participant_data.location_name.split(",")[0].strip()
        location_result = await session.execute(
            select(Location)
            .where(Location.area_name.ilike(area_name))  # type: ignore[attr-defined]
            .limit(1)
        )
        loc = location_result.scalar_one_or_none()
    lat = loc.lat if loc else DEFAULT_LAT
    lng = loc.lng if loc else DEFAULT_LNG
    
    # Create participant
    participant = Participant(
        event_id=event.id,
        name=participant_data.name,
        location_name=participant_data.location_name,
        is_host=participant_data.is_host,
        lat=lat,
        lng=lng
    )
    
    session.add(participant)
    await session.commit()
    await session.refresh(participant)
    
    # Create availability slots
    for availability_input in participant_data.availabilities:
        # Convert timezone-aware datetimes to naive UTC for database
        start_time = availability_input.start_time.replace(tzinfo=None) if availability_input.start_time.tzinfo else availability_input.start_time
        end_time = availability_input.end_time.replace(tzinfo=None) if availability_input.end_time.tzinfo else availability_input.end_time
        
        availability = Availability(
            participant_id=participant.id,
            start_time=start_time,
            end_time=end_time
        )
        session.add(availability)
    
    await session.commit()
    
    return participant


@router.post("/{slug}/decline", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
async def decline_event(
    slug: str,
    decline_data: DeclineCreate,
    session: AsyncSession = Depends(get_session)
):
    """
    Record that a person is declining the event invitation.
    Creates a Participant row with declined=True and no availability.
    """
    # Find event
    result = await session.execute(
        select(Event).where(Event.slug == slug)
    )
    event = result.scalar_one_or_none()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with slug '{slug}' not found"
        )

    participant = Participant(
        event_id=event.id,
        name=decline_data.name,
        location_name="",
        is_host=False,
        declined=True,
    )

    session.add(participant)
    await session.commit()
    await session.refresh(participant)

    return participant


@router.get("/{slug}/results", response_model=ResultsResponse)
async def get_results(
    slug: str,
    session: AsyncSession = Depends(get_session)
):
    """
    Calculate and return the "magic" results:
    - Best time window (maximum overlap)
    - Geographic centroid (fair meeting point)
    - Venue recommendations
    """
    # Find event
    result = await session.execute(
        select(Event).where(Event.slug == slug)
    )
    event = result.scalar_one_or_none()
    
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with slug '{slug}' not found"
        )
    
    # Get all participants
    participants_result = await session.execute(
        select(Participant).where(Participant.event_id == event.id)
    )
    participants = list(participants_result.scalars().all())

    # Separate active from declined participants
    active_participants = [p for p in participants if not p.declined]
    
    if not active_participants:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No participants have joined this event yet"
        )
    
    # Get all availabilities (only for active participants)
    participant_ids = [p.id for p in active_participants]
    availabilities_result = await session.execute(
        select(Availability).where(Availability.participant_id.in_(participant_ids))
    )
    availabilities = list(availabilities_result.scalars().all())
    
    # Calculate suggested time
    suggested_times = [
        SuggestedTime(
            start=w["start"],
            end=w["end"],
            participant_count=w["count"],
            is_full_match=w["is_full_match"],
        )
        for w in find_top_windows(availabilities, total_participants=len(active_participants))
    ]
    suggested_time = suggested_times[0] if suggested_times else None

    # Calculate suggested location (geometric median)
    suggested_location = None
    centroid = calculate_centroid(active_participants)
    if centroid:
        # Label: find the participant whose location is closest to the median
        def dist(p: Participant) -> float:
            if p.lat is None or p.lng is None:
                return float("inf")
            return ((p.lat - centroid["lat"]) ** 2 + (p.lng - centroid["lng"]) ** 2) ** 0.5

        closest = min(active_participants, key=dist)
        # Name the meeting point after the nearest known area; fall back to the closest participant's area
        neighborhood = (
            await nearest_area_label(session, centroid["lat"], centroid["lng"])
            or closest.location_name
        )
        suggested_location = SuggestedLocation(
            lat=centroid["lat"],
            lng=centroid["lng"],
            neighborhood=neighborhood
        )
    
    # Venue recommendations: local venues table first (category inferred from the event title),
    # then Google Places if a key is configured, then a static list.
    venue_recommendations: list[VenueRecommendation] = []
    if centroid:
        venue_recommendations = await find_nearby_venues(
            session, centroid["lat"], centroid["lng"], categories_for_event(event.event_type, event.title)
        )
    if not venue_recommendations and centroid and settings.GOOGLE_PLACES_API_KEY:
        try:
            venue_recommendations = await fetch_venue_recommendations(
                lat=centroid["lat"],
                lng=centroid["lng"],
                api_key=settings.GOOGLE_PLACES_API_KEY,
            )
        except Exception:
            # If the Places API call fails for any reason, degrade gracefully
            venue_recommendations = []

    if not venue_recommendations:
        # Static fallback (no API key or Places API unavailable)
        venue_recommendations = [
            VenueRecommendation(
                name="Toit Brewpub",
                type="Brewery & Restaurant",
                description="Popular microbrewery with craft beers and continental cuisine",
                estimated_price="₹₹₹"
            ),
            VenueRecommendation(
                name="Truffles",
                type="Cafe & Restaurant",
                description="Iconic burger joint known for its massive burgers and casual vibe",
                estimated_price="₹₹"
            ),
            VenueRecommendation(
                name="The Fatty Bao",
                type="Asian Gastrobar",
                description="Modern Asian restaurant with innovative small plates and cocktails",
                estimated_price="₹₹₹"
            )
        ]
    
    return ResultsResponse(
        event_title=event.title,
        suggested_time=suggested_time,
        suggested_times=suggested_times,
        suggested_location=suggested_location,
        venue_recommendations=venue_recommendations,
        total_participants=len(active_participants)
    )
