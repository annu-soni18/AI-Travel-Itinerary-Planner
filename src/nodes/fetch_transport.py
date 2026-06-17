import os
import requests
from dotenv import load_dotenv
from src.graph.state import TravelState
from src.utils.airport_resolver import resolve_airport
from src.utils.station_resolver import resolve_station
from src.utils.geocoder import get_coords
from geopy.distance import geodesic

load_dotenv()

AVIATIONSTACK_KEY = os.getenv("AVIATIONSTACK_API_KEY", "")
RAPIDAPI_KEY      = os.getenv("RAPIDAPI_KEY", "")

# ── Indian domestic fare estimates (₹ per km, round trip multiplier) ──
FARE_PER_KM   = 6.5   # rough domestic average
MIN_FARE      = 2500  # floor for any flight
ROUND_TRIP    = 1.85  # round trip is ~1.85x one way

def fetch_transport_node(state: TravelState) -> dict:
    mode = state["transport_mode"]
    if mode == "flight":
        return _fetch_flights(state)
    elif mode == "train":
        return _fetch_trains(state)
    else:
        return _fetch_bus(state)

# ── FLIGHTS ───────────────────────────────────────────────────────────────────

def _fetch_flights(state: TravelState) -> dict:
    src  = resolve_airport(state["source_city"])
    dest = resolve_airport(state["destination"])

    if not src:
        return _flight_fallback(state, f"No airport found for '{state['source_city']}'")
    if not dest:
        return _flight_fallback(state, f"No airport found for '{state['destination']}'")

    # ── Step 1: Check route via Aviationstack ──
    flight_label = f"{src['code']} → {dest['code']}"
    has_direct   = False
    carrier      = ""

    if AVIATIONSTACK_KEY:
        try:
            r = requests.get(
                "http://api.aviationstack.com/v1/flights",
                params={
                    "access_key":        AVIATIONSTACK_KEY,
                    "dep_iata":          src["code"],
                    "arr_iata":          dest["code"],
                    "flight_status":     "scheduled",
                    "limit":             3,
                },
                timeout=8,
            )
            data = r.json()
            flights = data.get("data", [])
            if flights:
                has_direct = True
                carrier    = flights[0].get("airline", {}).get("name", "")
                flight_label = f"{carrier} · {src['code']} → {dest['code']}"
        except Exception:
            pass

    # ── Step 2: Estimate fare from distance ──
    cost = _estimate_flight_cost(
        state["source_city"],
        state["destination"],
        state["num_travelers"]
    )

    note = "" if has_direct else f" (via hub — no direct {src['code']}→{dest['code']})"

    return {
        "source_code":        src["code"],
        "source_name":        src["name"],
        "dest_code":          dest["code"],
        "transport_options":  [],
        "selected_transport": {
            "label":    flight_label + note,
            "cost":     cost,
            "duration": _estimate_duration(state["source_city"], state["destination"]),
        },
        "transport_cost":    cost,
        "budget_remaining":  state["budget"] - cost,
    }

def _estimate_flight_cost(source: str, dest: str, travelers: int) -> int:
    c1 = get_coords(source)
    c2 = get_coords(dest)
    if not c1 or not c2:
        return 5000 * travelers
    dist = geodesic(c1, c2).km
    one_way = max(MIN_FARE, int(dist * FARE_PER_KM))
    return int(one_way * ROUND_TRIP) * travelers

def _estimate_duration(source: str, dest: str) -> str:
    c1 = get_coords(source)
    c2 = get_coords(dest)
    if not c1 or not c2:
        return "~2h"
    dist = geodesic(c1, c2).km
    # ~800 km/h cruise + 45min ground ops
    mins = int((dist / 800) * 60) + 45
    return f"~{mins // 60}h {mins % 60}m"

def _flight_fallback(state, reason):
    cost = _estimate_flight_cost(
        state["source_city"],
        state["destination"],
        state["num_travelers"]
    )
    src  = resolve_airport(state["source_city"])
    dest = resolve_airport(state["destination"])
    return {
        "source_code":        src["code"] if src else "UNK",
        "source_name":        src["name"] if src else state["source_city"],
        "dest_code":          dest["code"] if dest else "UNK",
        "transport_options":  [],
        "selected_transport": {
            "label": f"Flight · estimated — {reason}",
            "cost":  cost,
        },
        "transport_cost":    cost,
        "budget_remaining":  state["budget"] - cost,
    }

# ── TRAINS ────────────────────────────────────────────────────────────────────

def _fetch_trains(state: TravelState) -> dict:
    src  = resolve_station(state["source_city"])
    dest = resolve_station(state["destination"])

    if not src:
        return _train_fallback(state, f"No station found for '{state['source_city']}'")
    if not dest:
        return _train_fallback(state, f"No station found for '{state['destination']}'")

    # ── Try RapidAPI Indian Railways ──
    if RAPIDAPI_KEY:
        try:
            r = requests.get(
                "https://indian-railway-irctc.p.rapidapi.com/api/trains-between-stations",
                headers={
                    "X-RapidAPI-Key":  RAPIDAPI_KEY,
                    "X-RapidAPI-Host": "indian-railway-irctc.p.rapidapi.com",
                },
                params={
                    "fromStationCode": src["code"],
                    "toStationCode":   dest["code"],
                    "dateOfJourney":   state["travel_start"],
                },
                timeout=8,
            )
            data = r.json()
            trains = data.get("data", [])
            if trains:
                train = trains[0]
                fare_class = {"budget": "SL", "mid-range": "3A", "comfort": "2A"}
                cls  = fare_class.get(state.get("travel_style", "budget"), "SL")
                fare = int(train.get("fare", {}).get(cls, 600)) * state["num_travelers"]
                return {
                    "source_code":        src["code"],
                    "source_name":        src["name"],
                    "transport_options":  trains[:3],
                    "selected_transport": {
                        "label":    f"{train.get('train_name','Train')} ({train.get('train_number','')})",
                        "cost":     fare,
                        "duration": train.get("duration", ""),
                    },
                    "transport_cost":    fare,
                    "budget_remaining":  state["budget"] - fare,
                }
        except Exception:
            pass

    return _train_fallback(state, reason=None, src=src, dest=dest)

def _train_fallback(state, reason=None, src=None, dest=None):
    c1   = get_coords(state["source_city"])
    c2   = get_coords(state["destination"])
    dist = geodesic(c1, c2).km if c1 and c2 else 500
    # Fare per km based on travel style
    fare_per_km = {"budget": 0.8, "mid-range": 1.8, "comfort": 3.0}
    rate = fare_per_km.get(state.get("travel_style", "budget"), 0.8)
    cost = max(400, int(dist * rate * 1.9)) * state["num_travelers"]

    label = "Train · estimated fare"
    if reason:
        label += f" — {reason}"
    elif src and dest:
        label = f"{src['name']} → {dest['name']} · estimated"

    return {
        "source_code":        src["code"] if src else "UNK",
        "source_name":        src["name"] if src else state["source_city"],
        "transport_options":  [],
        "selected_transport": {"label": label, "cost": cost},
        "transport_cost":    cost,
        "budget_remaining":  state["budget"] - cost,
    }

# ── BUS ───────────────────────────────────────────────────────────────────────

def _fetch_bus(state: TravelState) -> dict:
    c1   = get_coords(state["source_city"])
    c2   = get_coords(state["destination"])
    dist = geodesic(c1, c2).km if c1 and c2 else 400
    cost = max(300, int(dist * 1.1)) * state["num_travelers"]
    return {
        "transport_cost":     cost,
        "budget_remaining":   state["budget"] - cost,
        "selected_transport": {"label": f"Bus · approx ₹{cost}", "cost": cost},
    }