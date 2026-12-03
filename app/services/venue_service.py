"""
Venue recommendations from the local `venues` table (no external API).
"""
import math
from typing import List, Optional, Tuple
from urllib.parse import quote_plus

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.venue import Venue
from app.schemas.results import VenueRecommendation

MAX_RESULTS = 3
SEARCH_RADII_KM = (2, 4, 8, 15)  # widen the search until enough distinct venues are found

# First matching rule wins. Events have no type field, so the title decides what to suggest.
_TITLE_RULES: List[Tuple[Tuple[str, ...], List[str]]] = [
    (("movie", "film", "cinema", "screening"), ["movies"]),
    (("bowling", "bowl"), ["bowling"]),
    (("arcade", "gaming", "video game"), ["arcade"]),
    (("turf", "cricket", "football", "futsal", "badminton", "sport", "match"), ["sports"]),
    (("breakfast", "brunch"), ["cafe", "restaurant"]),
    (("coffee", "cafe", "café", "tea"), ["cafe"]),
]
DEFAULT_CATEGORIES = ["restaurant"]  # lunch, dinner, anything unrecognised

_CATEGORY_LABELS = {
    "restaurant": "Restaurant",
    "cafe": "Café",
    "movies": "Movie theatre",
    "sports": "Sports venue",
    "bowling": "Bowling alley",
    "arcade": "Arcade",
}


def infer_categories(title: str) -> List[str]:
    t = title.lower()
    for keywords, categories in _TITLE_RULES:
        if any(k in t for k in keywords):
            return categories
    return DEFAULT_CATEGORIES


EVENT_TYPE_CATEGORIES = {
    "food": ["restaurant"],
    "coffee": ["cafe"],
    "movies": ["movies"],
    "sports": ["sports"],
    "bowling": ["bowling"],
    "arcade": ["arcade"],
}


def categories_for_event(event_type: Optional[str], title: str) -> List[str]:
    if event_type in EVENT_TYPE_CATEGORIES:
        return list(EVENT_TYPE_CATEGORIES[event_type])
    return infer_categories(title)


def _distance_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat, dlng = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlng / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _quality(v: Venue) -> float:
    """Higher is better. Places found in both sources are the most trustworthy."""
    if v.source == "both":
        return max(v.confidence or 0.0, 0.9)
    return v.confidence if v.confidence is not None else 0.6


def _label(v: Venue) -> str:
    if v.subtype:
        parts = [p.strip().replace("_", " ") for p in v.subtype.replace(";", ",").split(",") if p.strip()]
        if parts:
            return ", ".join(p.capitalize() for p in parts[:2])
    return _CATEGORY_LABELS.get(v.category, "Venue")


def _maps_url(v: Venue) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{v.name} {v.lat},{v.lng}")


async def find_nearby_venues(
    session: AsyncSession, lat: float, lng: float, categories: List[str], limit: int = MAX_RESULTS
) -> List[VenueRecommendation]:
    ranked: List[Tuple[Venue, float]] = []
    for radius in SEARCH_RADII_KM:
        dlat = radius / 111.0
        dlng = radius / (111.0 * max(math.cos(math.radians(lat)), 0.01))
        result = await session.execute(
            select(Venue).where(
                Venue.category.in_(categories),  # type: ignore[attr-defined]
                Venue.lat.between(lat - dlat, lat + dlat),  # type: ignore[attr-defined]
                Venue.lng.between(lng - dlng, lng + dlng),  # type: ignore[attr-defined]
            )
        )
        candidates = [(v, _distance_km(lat, lng, v.lat, v.lng)) for v in result.scalars().all()]
        ranked = [(v, d) for v, d in candidates if d <= radius]
        if len({v.name.lower() for v, _ in ranked}) >= limit:
            break

    # Best quality first (in 0.1 steps so distance can break ties), then nearest. One entry per name.
    ranked.sort(key=lambda vd: (-round(_quality(vd[0]), 1), vd[1]))
    picked: List[Tuple[Venue, float]] = []
    seen = set()
    for v, d in ranked:
        key = v.name.strip().lower()
        if key in seen:
            continue
        seen.add(key)
        picked.append((v, d))
        if len(picked) == limit:
            break

    return [
        VenueRecommendation(
            name=v.name,
            type=_label(v),
            description="",
            estimated_price=None,
            address=v.address,
            maps_url=_maps_url(v),
            distance_km=round(d, 1),
        )
        for v, d in picked
    ]


# Well-known Bengaluru areas used to name the meeting point (the locations table also holds
# hundreds of small layouts/villages that nobody recognises).
MAJOR_AREAS = {
    "indiranagar", "koramangala", "hsr layout", "whitefield", "marathahalli", "jayanagar",
    "jp nagar", "banashankari", "malleswaram", "rajajinagar", "yelahanka", "hebbal",
    "btm layout", "bellanduru", "electronic city", "basavanagudi", "frazer town",
    "kammanahalli", "banaswadi", "domlur", "ulsoor", "shivajinagar", "sadashivanagar",
    "peenya", "jalahalli", "sarjapura", "bommanahalli", "hennur", "kalyan nagar",
    "rt nagar", "mathikere", "vidyaranyapura", "sahakaranagara", "kengeri", "richmond town",
    "kr puram", "mahadevapura", "hoodi", "varthur", "basaveshwaranagar", "nagarbhavi",
    "rajarajeshwari nagar", "hanumanthanagar", "seshadripuram", "vasanth nagar",
    "thanisandra", "jakkur", "c v raman nagar", "ramamurthy nagar", "madiwala",
    "wilson garden", "brookefield", "cox town", "lingarajapuram", "chamarajpet",
    "uttarahalli", "sanjay nagar", "brigade gateway", "devanahalli",
}
_DISPLAY = {"bellanduru": "Bellandur", "sarjapura": "Sarjapur", "malleswaram": "Malleshwaram",
            "sahakaranagara": "Sahakar Nagar"}


async def nearest_area_label(session: AsyncSession, lat: float, lng: float) -> Optional[str]:
    """Name of the closest *major* area to a point, e.g. "Hebbal, Bengaluru" (None if nothing within 9 km)."""
    from app.models.location import Location

    radius = 9
    dlat = radius / 111.0
    dlng = radius / (111.0 * max(math.cos(math.radians(lat)), 0.01))
    result = await session.execute(
        select(Location).where(
            Location.lat.between(lat - dlat, lat + dlat),  # type: ignore[attr-defined]
            Location.lng.between(lng - dlng, lng + dlng),  # type: ignore[attr-defined]
        )
    )
    areas = [a for a in result.scalars().all() if a.area_name.lower() in MAJOR_AREAS]
    if not areas:
        return None
    best = min(areas, key=lambda a: _distance_km(lat, lng, a.lat, a.lng))
    name = _DISPLAY.get(best.area_name.lower(), best.area_name)
    return f"{name}, {best.city}"
