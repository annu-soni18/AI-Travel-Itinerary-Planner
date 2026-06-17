"""
Computes effective sightseeing hours per day based on
transport mode, arrival time, and departure time.
"""

from __future__ import annotations
from datetime import date, timedelta


def build_day_schedule(
    travel_date: date,
    return_date: date,
    transport_mode: str,
    duration_hrs: float = 0,
    departure_time_str: str = "06:00",
) -> list[dict]:
    """
    Returns a list of day dicts with:
      date, day_number, status, available_from, usable_hours, note
    """
    total_days = (return_date - travel_date).days + 1
    schedule = []

    for i in range(total_days):
        current_date = travel_date + timedelta(days=i)
        day_num = i + 1
        date_str = current_date.strftime("%b %d")

        if day_num == 1:
            # First day — depends on transport
            if transport_mode == "Flight":
                arrival_hour = _estimate_flight_arrival_hour(departure_time_str, duration_hrs)
                status, avail_from, usable, note = _classify_arrival_day(arrival_hour, "flight")
            elif transport_mode == "Train":
                # Trains often depart late night, arrive 1-2 days later
                if duration_hrs > 20:
                    # Will arrive on day 2, day 1 is departure (travel day)
                    schedule.append({
                        "date": date_str,
                        "day_number": day_num,
                        "status": "departure",
                        "available_from": None,
                        "usable_hours": 0,
                        "note": "Travel day — overnight train journey begins",
                    })
                    continue
                else:
                    arrival_hour = _estimate_train_arrival_hour(duration_hrs)
                    status, avail_from, usable, note = _classify_arrival_day(arrival_hour, "train")
            else:
                # Bus
                arrival_hour = _estimate_bus_arrival_hour(duration_hrs)
                status, avail_from, usable, note = _classify_arrival_day(arrival_hour, "bus")

        elif transport_mode == "Train" and duration_hrs > 20 and day_num == 2:
            # Train arrival day — after overnight journey
            arrival_hour = _estimate_train_arrival_hour(duration_hrs - 12)
            status, avail_from, usable, note = _classify_arrival_day(arrival_hour, "train_overnight")

        elif day_num == total_days:
            # Last day — departure
            dep_hour = _parse_hour(departure_time_str)
            status, avail_from, usable, note = _classify_departure_day(dep_hour)

        else:
            status = "full"
            avail_from = "09:00"
            usable = 12
            note = "Full sightseeing day"

        schedule.append({
            "date": date_str,
            "day_number": day_num,
            "status": status,
            "available_from": avail_from,
            "usable_hours": usable,
            "note": note,
        })

    return schedule


def _classify_arrival_day(arrival_hour: int, mode: str) -> tuple:
    if mode in ("train_overnight",):
        # After overnight train — buffer for freshen up
        avail = min(arrival_hour + 3, 14)
        usable = max(20 - avail, 2)
        return "train_arrival", f"{avail:02d}:00", usable, "Arrival after overnight train — light morning, freshen up first"

    if arrival_hour >= 18:
        return "late_arrival", f"{arrival_hour}:00", 2, "Late arrival — check in and rest only"
    elif arrival_hour >= 14:
        return "afternoon_arrival", f"{arrival_hour}:00", 5, "Afternoon arrival — evening explore"
    elif arrival_hour >= 10:
        return "midday_arrival", f"{arrival_hour}:00", 8, "Midday arrival — afternoon and evening free"
    else:
        return "morning_arrival", f"{arrival_hour}:00", 11, "Morning arrival — nearly full day available"


def _classify_departure_day(dep_hour: int) -> tuple:
    if dep_hour < 8:
        return "early_departure", None, 0, "Early departure — no sightseeing, straight to airport/station"
    elif dep_hour < 12:
        return "morning_departure", "09:00", 2, "Morning departure — quick breakfast only"
    elif dep_hour < 16:
        return "afternoon_departure", "09:00", 5, "Afternoon departure — morning sightseeing possible"
    else:
        return "evening_departure", "09:00", 9, "Evening departure — almost full day available"


def _estimate_flight_arrival_hour(dep_time_str: str, duration_hrs: float) -> int:
    dep_hour = _parse_hour(dep_time_str)
    return min(int(dep_hour + duration_hrs + 1), 23)  # +1 for travel to airport


def _estimate_train_arrival_hour(duration_hrs: float) -> int:
    # Assume trains depart around 22:00
    dep_hour = 22
    raw = (dep_hour + duration_hrs) % 24
    return int(raw)


def _estimate_bus_arrival_hour(duration_hrs: float) -> int:
    dep_hour = 6
    return min(int(dep_hour + duration_hrs), 22)


def _parse_hour(time_str: str) -> int:
    try:
        return int(time_str.split(":")[0])
    except Exception:
        return 8
