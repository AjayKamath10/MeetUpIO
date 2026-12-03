from datetime import datetime
from typing import List, Dict, Optional
from app.models.participant import Participant
from app.models.availability import Availability
import math


def calculate_geometric_median(participants: List[Participant]) -> Optional[Dict[str, float]]:
    """
    Calculate the geographic median (1-median) using the Weiszfeld algorithm.

    This minimises the sum of straight-line distances from the result point
    to all participant locations — fairer than the arithmetic mean when
    one participant is a significant outlier.

    Args:
        participants: List of participants with lat/lng coordinates

    Returns:
        Dictionary with 'lat' and 'lng' keys, or None if no valid coordinates
    """
    coords = [
        (p.lat, p.lng)
        for p in participants
        if p.lat is not None and p.lng is not None
    ]

    if not coords:
        return None

    if len(coords) == 1:
        return {"lat": coords[0][0], "lng": coords[0][1]}

    # Initialise with arithmetic mean
    est_lat = sum(lat for lat, _ in coords) / len(coords)
    est_lng = sum(lng for _, lng in coords) / len(coords)

    MAX_ITERATIONS = 300
    EPSILON = 1e-7  # ~1 cm precision at city scale

    for _ in range(MAX_ITERATIONS):
        weights, w_lat, w_lng = 0.0, 0.0, 0.0

        for lat, lng in coords:
            dist = math.sqrt((est_lat - lat) ** 2 + (est_lng - lng) ** 2)
            if dist < EPSILON:
                # Current estimate coincides with this point — skip to avoid /0
                continue
            w = 1.0 / dist
            weights += w
            w_lat += w * lat
            w_lng += w * lng

        if weights == 0:
            # All points coincide with the estimate — we're done
            break

        new_lat = w_lat / weights
        new_lng = w_lng / weights

        if math.sqrt((new_lat - est_lat) ** 2 + (new_lng - est_lng) ** 2) < EPSILON:
            est_lat, est_lng = new_lat, new_lng
            break

        est_lat, est_lng = new_lat, new_lng

    return {"lat": est_lat, "lng": est_lng}


# Keep the old name as an alias so callers can be updated gradually
calculate_centroid = calculate_geometric_median


def find_overlap(availabilities: List[Availability]) -> Optional[Dict]:
    """
    Find the time window where the maximum number of participants overlap.
    
    Algorithm:
    1. Create a list of all time points (start and end times)
    2. Sort them chronologically
    3. Track how many people are available at each interval
    4. Return the longest interval with the highest participant count
    
    Args:
        availabilities: List of availability time slots
        
    Returns:
        Dictionary with 'start', 'end' (datetime), and 'count' (int) of participants,
        or None if no availabilities exist
    """
    if not availabilities:
        return None
    
    # Create events for each time point (start = +1 person, end = -1 person)
    events = []
    for avail in availabilities:
        events.append((avail.start_time, 1))  # Person becomes available
        events.append((avail.end_time, -1))   # Person becomes unavailable
    
    # Sort events by time
    events.sort(key=lambda x: x[0])
    
    # Track overlaps
    current_count = 0
    max_count = 0
    best_start = None
    best_end = None
    interval_start = None
    
    for i, (time, delta) in enumerate(events):
        # Update count
        prev_count = current_count
        current_count += delta
        
        # If we're entering a new interval with people
        if prev_count == 0 and current_count > 0:
            interval_start = time
        
        # If we're leaving an interval
        if prev_count > 0 and current_count == 0:
            if prev_count > max_count or (prev_count == max_count and interval_start and best_start and (time - interval_start) > (best_end - best_start)):
                max_count = prev_count
                best_start = interval_start
                best_end = time
        
        # If count increased to a new maximum within an interval
        if current_count > max_count and i + 1 < len(events):
            max_count = current_count
            best_start = time
            # Find when this interval ends (when count drops below max)
            for j in range(i + 1, len(events)):
                future_time, future_delta = events[j]
                temp_count = current_count
                for k in range(i + 1, j + 1):
                    temp_count += events[k][1]
                if temp_count < max_count:
                    best_end = events[j][0]
                    break
            else:
                best_end = events[-1][0]
    
    # Handle case where we're still in an interval at the end
    if current_count > 0 and not best_end:
        if current_count >= max_count:
            max_count = current_count
            best_start = interval_start
            best_end = events[-1][0]
    
    if best_start is None or best_end is None or max_count == 0:
        # Fallback: return the first availability slot
        first = availabilities[0]
        return {
            "start": first.start_time,
            "end": first.end_time,
            "count": 1
        }
    
    return {
        "start": best_start,
        "end": best_end,
        "count": max_count
    }


def find_top_windows(
    availabilities,
    total_participants: int,
    k: int = 3,
    min_ratio: float = 0.5,
) -> List[Dict]:
    """
    Return up to k non-overlapping time windows ranked by how many distinct
    participants are free for the whole window.

    Windows with fewer than ceil(min_ratio * total_participants) people
    (and at least 1) are dropped. Ranking: count desc, duration desc, start asc.
    Each dict has 'start', 'end', 'count' and 'is_full_match'.
    """
    if not availabilities or k <= 0:
        return []

    # 1. Merge each participant's slots so they count once.
    per_person: Dict = {}
    for a in availabilities:
        if a.end_time > a.start_time:
            per_person.setdefault(a.participant_id, []).append((a.start_time, a.end_time))

    deltas: Dict[datetime, int] = {}
    for slots in per_person.values():
        slots.sort()
        cur_s, cur_e = slots[0]
        for s, e in slots[1:]:
            if s <= cur_e:
                cur_e = max(cur_e, e)
            else:
                deltas[cur_s] = deltas.get(cur_s, 0) + 1
                deltas[cur_e] = deltas.get(cur_e, 0) - 1
                cur_s, cur_e = s, e
        deltas[cur_s] = deltas.get(cur_s, 0) + 1
        deltas[cur_e] = deltas.get(cur_e, 0) - 1

    # 2. Sweep over boundaries; merge contiguous intervals with equal count.
    threshold = max(1, math.ceil(min_ratio * total_participants))
    times = sorted(deltas)
    windows: List[Dict] = []
    count = 0
    for i, t in enumerate(times[:-1]):
        count += deltas[t]
        nxt = times[i + 1]
        if count < threshold:
            continue
        last = windows[-1] if windows else None
        if last and last["end"] == t and last["count"] == count:
            last["end"] = nxt
        else:
            windows.append({"start": t, "end": nxt, "count": count})

    # 3. Rank and pick non-overlapping windows.
    windows.sort(key=lambda w: (-w["count"], -(w["end"] - w["start"]), w["start"]))
    chosen: List[Dict] = []
    for w in windows:
        if any(w["start"] < c["end"] and c["start"] < w["end"] for c in chosen):
            continue
        w["is_full_match"] = w["count"] == total_participants
        chosen.append(w)
        if len(chosen) >= k:
            break
    return chosen
