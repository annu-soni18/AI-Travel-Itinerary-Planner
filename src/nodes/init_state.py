from datetime import datetime
from src.graph.state import TravelState

def _classify_day(arrival_time: str = None, departure_time: str = None) -> dict:
    """Classify a day as arrival / full / departure with usable hours and note."""
    if arrival_time:
        hour = int(arrival_time.split(":")[0])
        if hour >= 16:
            return {"status": "arrival", "available_from": arrival_time, "usable_hours": 2,  "note": "Late arrival — rest only"}
        elif hour >= 12:
            return {"status": "arrival", "available_from": arrival_time, "usable_hours": 5,  "note": "Afternoon arrival — light explore"}
        else:
            return {"status": "arrival", "available_from": arrival_time, "usable_hours": 10, "note": "Morning arrival — near full day"}
    if departure_time:
        hour = int(departure_time.split(":")[0])
        if hour < 10:
            return {"status": "departure", "available_from": "09:00", "usable_hours": 0,  "note": "Early departure — pack and leave"}
        elif hour < 14:
            return {"status": "departure", "available_from": "09:00", "usable_hours": 3,  "note": "Morning only before departure"}
        else:
            return {"status": "departure", "available_from": "09:00", "usable_hours": 6,  "note": "Afternoon departure — half day free"}
    return {"status": "full", "available_from": "09:00", "usable_hours": 12, "note": "Full sightseeing day"}

def init_state_node(state: TravelState) -> dict:
    start = datetime.strptime(state["travel_start"], "%Y-%m-%d")
    end   = datetime.strptime(state["travel_end"],   "%Y-%m-%d")
    total_days = (end - start).days + 1

    # Build per-day schedule
    day_schedule = []
    for i in range(total_days):
        d = start.replace(day=start.day + i)
        date_str = d.strftime("%b %d")
        if i == 0:
            info = _classify_day(arrival_time="14:00")
        elif i == total_days - 1:
            info = _classify_day(departure_time="11:00")
        else:
            info = _classify_day()
        day_schedule.append({"day_number": i + 1, "date": date_str, **info})

    effective_days = sum(1 for d in day_schedule if d["usable_hours"] >= 8)

    return {
        "total_days":     total_days,
        "effective_days": effective_days,
        "day_schedule":   day_schedule,
    }
