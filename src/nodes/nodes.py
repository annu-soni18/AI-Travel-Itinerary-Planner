"""
All LangGraph node functions for the travel planner.
Each node receives TravelState and returns a partial state update.
"""

from __future__ import annotations
import os
import json
import requests
from datetime import date
from groq import Groq

from src.utils.journey_calculator import build_day_schedule

# ── Groq client ──
_groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
_MODEL = "llama-3.3-70b-versatile"


# ─────────────────────────────────────────────
# NODE 1 — Initialize state
# ─────────────────────────────────────────────
def node_init_state(state: dict) -> dict:
    return {
        "budget_remaining": state["budget"],
        "cost_breakdown": {},
        "replan_count": 0,
        "budget_valid": False,
        "error": None,
    }


# ─────────────────────────────────────────────
# NODE 2 — Fetch transport cost + build day schedule
# ─────────────────────────────────────────────
def node_fetch_transport(state: dict) -> dict:
    mode = state.get("transport_mode", "Flight")
    hub = state.get("resolved_hub", {})
    travel_date = date.fromisoformat(state["travel_date"])
    return_date = date.fromisoformat(state["return_date"])

    if mode == "Flight":
        cost = hub.get("est_fare", 7000)
        detail = f"{hub.get('code','?')} → GOI via Amadeus"
        duration_hrs = 3.5
    elif mode == "Train":
        fares = hub.get("fares", {})
        style = state.get("travel_style", "Budget")
        if style == "Budget":
            cost = fares.get("Sleeper (SL)", 600) * 2  # round trip
            detail = f"Sleeper class · {hub.get('code','?')} → MAO"
        elif style == "Mid-range":
            cost = fares.get("3rd AC (3AC)", 1600) * 2
            detail = f"3AC · {hub.get('code','?')} → MAO"
        else:
            cost = fares.get("2nd AC (2AC)", 2400) * 2
            detail = f"2AC · {hub.get('code','?')} → MAO"
        duration_hrs = hub.get("duration_hrs", 24)
    else:
        # Bus
        cost = 1200
        detail = "State bus / sleeper coach"
        duration_hrs = 16

    day_schedule = build_day_schedule(
        travel_date=travel_date,
        return_date=return_date,
        transport_mode=mode,
        duration_hrs=duration_hrs,
    )

    budget_remaining = state["budget"] - cost
    cost_breakdown = {mode.lower(): cost}

    return {
        "transport_cost": cost,
        "transport_detail": detail,
        "duration_hrs": duration_hrs,
        "day_schedule": day_schedule,
        "budget_remaining": budget_remaining,
        "cost_breakdown": cost_breakdown,
    }


# ─────────────────────────────────────────────
# NODE 3 — Fetch hotels
# ─────────────────────────────────────────────
def node_fetch_hotels(state: dict) -> dict:
    destination = state.get("destination", "")
    budget_remaining = state.get("budget_remaining", 5000)
    travel_date = state.get("travel_date", "")
    return_date = state.get("return_date", "")
    style = state.get("travel_style", "Budget")
    num_travelers = state.get("num_travelers", 1)

    nights = (
        date.fromisoformat(return_date) - date.fromisoformat(travel_date)
    ).days or 1

    # Budget per night
    nightly_budget = (budget_remaining * 0.3) / nights

    # Try Google Places API
    hotels = _fetch_places_hotels(destination, style, nightly_budget)

    if not hotels:
        # Fallback: curated static options
        hotels = _static_hotels(destination, style, nightly_budget)

    # Pick best hotel
    selected = hotels[0] if hotels else {
        "name": "Budget guesthouse",
        "price_per_night": int(nightly_budget),
        "rating": 3.5,
        "area": destination,
    }

    hotel_total = selected["price_per_night"] * nights * num_travelers
    new_breakdown = {**state.get("cost_breakdown", {}), "hotel": hotel_total}

    return {
        "hotels": hotels,
        "cost_breakdown": new_breakdown,
        "budget_remaining": state["budget_remaining"] - hotel_total,
    }


def _fetch_places_hotels(destination: str, style: str, nightly_budget: float) -> list[dict]:
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        return []
    try:
        query = f"budget hotel {destination}" if style == "Budget" else f"hotel {destination}"
        resp = requests.get(
            "https://maps.googleapis.com/maps/api/place/textsearch/json",
            params={"query": query, "key": api_key, "type": "lodging"},
            timeout=6,
        )
        results = resp.json().get("results", [])[:5]
        hotels = []
        for r in results:
            price_level = r.get("price_level", 2)
            est_price = [400, 700, 1500, 3000, 6000][min(price_level, 4)]
            hotels.append({
                "name": r.get("name", "Hotel"),
                "price_per_night": est_price,
                "rating": r.get("rating", 3.5),
                "area": destination,
                "place_id": r.get("place_id", ""),
            })
        return sorted(hotels, key=lambda h: abs(h["price_per_night"] - nightly_budget))
    except Exception:
        return []


def _static_hotels(destination: str, style: str, nightly_budget: float) -> list[dict]:
    dest = destination.lower()
    options = {
        "goa": [
            {"name": "Zostel Goa", "price_per_night": 700, "rating": 4.3, "area": "Panaji"},
            {"name": "Jungle By Sturmfrei", "price_per_night": 1200, "rating": 4.4, "area": "Anjuna"},
            {"name": "The Postcard Cuelim", "price_per_night": 8000, "rating": 4.7, "area": "South Goa"},
        ],
        "delhi": [
            {"name": "Stops Hostel", "price_per_night": 600, "rating": 4.2, "area": "Paharganj"},
            {"name": "Hotel City Star", "price_per_night": 1400, "rating": 3.8, "area": "Karol Bagh"},
            {"name": "The Leela Palace", "price_per_night": 15000, "rating": 4.9, "area": "Chanakyapuri"},
        ],
        "mumbai": [
            {"name": "Backpacker Panda", "price_per_night": 650, "rating": 4.1, "area": "Colaba"},
            {"name": "Hotel Suba International", "price_per_night": 2200, "rating": 3.9, "area": "Santacruz"},
        ],
    }
    hotels = options.get(dest, [
        {"name": f"Budget Inn {destination}", "price_per_night": int(nightly_budget), "rating": 3.5, "area": destination},
    ])
    return sorted(hotels, key=lambda h: abs(h["price_per_night"] - nightly_budget))


# ─────────────────────────────────────────────
# NODE 4 — Fetch weather
# ─────────────────────────────────────────────
def node_fetch_weather(state: dict) -> dict:
    destination = state.get("destination", "")
    travel_date = state.get("travel_date", "")
    api_key = os.getenv("OPENWEATHER_API_KEY")

    weather = _fetch_openweather(destination, api_key)
    if not weather:
        weather = _static_weather(destination, travel_date)

    return {"weather": weather}


def _fetch_openweather(destination: str, api_key: str | None) -> dict | None:
    if not api_key:
        return None
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": f"{destination},IN", "appid": api_key, "units": "metric"},
            timeout=5,
        )
        data = resp.json()
        return {
            "condition": data["weather"][0]["description"].title(),
            "temp_c": round(data["main"]["temp"]),
            "humidity": data["main"]["humidity"],
            "rain_chance": "Low",
            "advisory": _weather_advisory(data["weather"][0]["main"], data["main"]["temp"]),
        }
    except Exception:
        return None


def _static_weather(destination: str, travel_date: str) -> dict:
    month = int(travel_date[5:7]) if travel_date else 12
    dest = destination.lower()
    if dest == "goa":
        if month in (11, 12, 1, 2):
            return {"condition": "Sunny", "temp_c": 31, "humidity": 65, "rain_chance": "5%", "advisory": "Ideal season — carry sunscreen"}
        elif month in (6, 7, 8, 9):
            return {"condition": "Heavy monsoon", "temp_c": 26, "humidity": 92, "rain_chance": "90%", "advisory": "Monsoon season — beaches closed, waterfalls beautiful"}
    return {"condition": "Pleasant", "temp_c": 28, "humidity": 60, "rain_chance": "10%", "advisory": "Good weather for travel"}


def _weather_advisory(condition: str, temp: float) -> str:
    if condition in ("Rain", "Drizzle", "Thunderstorm"):
        return "Rain expected — carry a light jacket and waterproof bag"
    if temp > 38:
        return "Very hot — plan outdoor activities before 11 AM"
    if temp < 12:
        return "Cold — carry warm layers"
    return "Comfortable weather — no special preparation needed"


# ─────────────────────────────────────────────
# NODE 5 — Fetch activities (Google Places)
# ─────────────────────────────────────────────
def node_fetch_activities(state: dict) -> dict:
    destination = state.get("destination", "")
    budget_remaining = state.get("budget_remaining", 3000)
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")

    activities = _fetch_places_activities(destination, api_key)
    if not activities:
        activities = _static_activities(destination)

    # Estimate activity budget: 20% of remaining
    activity_budget = int(budget_remaining * 0.2)
    new_breakdown = {**state.get("cost_breakdown", {}), "activities": activity_budget}

    return {
        "activities": activities,
        "cost_breakdown": new_breakdown,
        "budget_remaining": state["budget_remaining"] - activity_budget,
    }


def _fetch_places_activities(destination: str, api_key: str | None) -> list[dict]:
    if not api_key:
        return []
    try:
        resp = requests.get(
            "https://maps.googleapis.com/maps/api/place/textsearch/json",
            params={
                "query": f"tourist attractions {destination} India",
                "key": api_key,
                "type": "tourist_attraction",
            },
            timeout=6,
        )
        results = resp.json().get("results", [])[:8]
        return [
            {
                "name": r.get("name", ""),
                "rating": r.get("rating", 4.0),
                "address": r.get("formatted_address", ""),
                "place_id": r.get("place_id", ""),
                "est_cost": 0,
            }
            for r in results
        ]
    except Exception:
        return []


def _static_activities(destination: str) -> list[dict]:
    dest = destination.lower()
    catalog = {
        "goa": [
            {"name": "Dudhsagar Falls", "rating": 4.6, "est_cost": 850, "type": "nature"},
            {"name": "Baga Beach", "rating": 4.2, "est_cost": 0, "type": "beach"},
            {"name": "Old Goa Churches", "rating": 4.5, "est_cost": 0, "type": "heritage"},
            {"name": "Savoi Spice Plantation", "rating": 4.3, "est_cost": 400, "type": "experience"},
            {"name": "Anjuna Flea Market", "rating": 4.1, "est_cost": 0, "type": "market"},
            {"name": "Fort Aguada", "rating": 4.4, "est_cost": 50, "type": "heritage"},
            {"name": "Calangute Beach", "rating": 4.0, "est_cost": 0, "type": "beach"},
            {"name": "Miramar Beach", "rating": 3.9, "est_cost": 0, "type": "beach"},
        ],
        "delhi": [
            {"name": "Qutub Minar", "rating": 4.5, "est_cost": 40, "type": "heritage"},
            {"name": "Red Fort", "rating": 4.3, "est_cost": 50, "type": "heritage"},
            {"name": "India Gate", "rating": 4.6, "est_cost": 0, "type": "landmark"},
            {"name": "Humayun's Tomb", "rating": 4.6, "est_cost": 40, "type": "heritage"},
            {"name": "Chandni Chowk", "rating": 4.2, "est_cost": 0, "type": "market"},
            {"name": "Lotus Temple", "rating": 4.5, "est_cost": 0, "type": "landmark"},
        ],
    }
    return catalog.get(dest, [{"name": f"City tour of {destination}", "rating": 4.0, "est_cost": 500, "type": "general"}])


# ─────────────────────────────────────────────
# NODE 6 — Enrich activities with LLM
# ─────────────────────────────────────────────
def node_enrich_activities(state: dict) -> dict:
    destination = state.get("destination", "")
    activities = state.get("activities", [])
    weather = state.get("weather", {})
    style = state.get("travel_style", "Budget")

    activity_names = [a["name"] for a in activities[:6]]

    prompt = f"""You are a local travel expert for {destination}, India.
For each place listed, provide a JSON array with these exact fields:
- name: exact place name as given
- best_time: best time of day to visit (e.g. "7–9 AM", "After 4 PM")
- food_nearby: one specific dish + restaurant name + rough price in INR (e.g. "Fish thali at Viva Panjim · ₹180")
- local_tip: one insider tip a tourist wouldn't know (max 20 words)
- significance: one line on why this place matters (max 15 words)
- est_duration_hrs: how many hours to spend here (number)

Current weather: {weather.get('condition', 'Pleasant')}, {weather.get('temp_c', 28)}°C
Travel style: {style}

Places: {json.dumps(activity_names)}

Respond ONLY with a valid JSON array. No preamble, no markdown."""

    try:
        resp = _groq.chat.completions.create(
            model=_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=1500,
        )
        raw = resp.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        enriched = json.loads(raw)

        # Merge enrichment back into activity dicts
        enriched_map = {e["name"]: e for e in enriched}
        merged = []
        for activity in activities[:6]:
            base = dict(activity)
            extra = enriched_map.get(activity["name"], {})
            base.update(extra)
            merged.append(base)

        return {"enriched_activities": merged}
    except Exception:
        # Fallback: return activities unenriched
        return {"enriched_activities": activities}


# ─────────────────────────────────────────────
# NODE 7 — Estimate food budget
# ─────────────────────────────────────────────
def node_estimate_costs(state: dict) -> dict:
    style = state.get("travel_style", "Budget")
    day_schedule = state.get("day_schedule", [])
    num_travelers = state.get("num_travelers", 1)

    sightseeing_days = sum(1 for d in day_schedule if d.get("usable_hours", 0) >= 4)
    sightseeing_days = max(sightseeing_days, 1)

    daily_food = {"Budget": 400, "Mid-range": 800, "Luxury": 2000}.get(style, 400)
    food_total = daily_food * sightseeing_days * num_travelers

    # Local transport estimate
    local_transport = 300 * sightseeing_days * num_travelers

    new_breakdown = {
        **state.get("cost_breakdown", {}),
        "food": food_total,
        "local_transport": local_transport,
    }

    total_spent = sum(new_breakdown.values())
    budget_remaining = state["budget"] - total_spent

    return {
        "cost_breakdown": new_breakdown,
        "budget_remaining": budget_remaining,
    }


# ─────────────────────────────────────────────
# NODE 8 — Budget validator
# ─────────────────────────────────────────────
def node_validate_budget(state: dict) -> dict:
    budget = state.get("budget", 0)
    cost_breakdown = state.get("cost_breakdown", {})
    total = sum(cost_breakdown.values())
    replan_count = state.get("replan_count", 0)

    if total <= budget or replan_count >= 2:
        return {
            "budget_valid": True,
            "budget_remaining": budget - total,
        }

    # Over budget — downgrade hotel
    breakdown = dict(cost_breakdown)
    overage = total - budget

    if "hotel" in breakdown and breakdown["hotel"] > 0:
        reduction = min(overage, breakdown["hotel"] * 0.3)
        breakdown["hotel"] = int(breakdown["hotel"] - reduction)

    if "activities" in breakdown and sum(breakdown.values()) > budget:
        breakdown["activities"] = int(breakdown["activities"] * 0.7)

    if "food" in breakdown and sum(breakdown.values()) > budget:
        breakdown["food"] = int(breakdown["food"] * 0.8)

    new_total = sum(breakdown.values())

    return {
        "cost_breakdown": breakdown,
        "budget_remaining": budget - new_total,
        "budget_valid": new_total <= budget,
        "replan_count": replan_count + 1,
    }


def should_replan(state: dict) -> str:
    """Edge condition: loop back or continue to generation."""
    if state.get("budget_valid") or state.get("replan_count", 0) >= 2:
        return "generate"
    return "replan"


# ─────────────────────────────────────────────
# NODE 9 — Generate itinerary
# ─────────────────────────────────────────────
def node_generate_itinerary(state: dict) -> dict:
    destination = state.get("destination", "")
    source_city = state.get("source_city", "")
    day_schedule = state.get("day_schedule", [])
    enriched_activities = state.get("enriched_activities", state.get("activities", []))
    weather = state.get("weather", {})
    cost_breakdown = state.get("cost_breakdown", {})
    hotels = state.get("hotels", [])
    transport_detail = state.get("transport_detail", "")
    style = state.get("travel_style", "Budget")
    budget_remaining = state.get("budget_remaining", 0)
    num_travelers = state.get("num_travelers", 1)

    hotel = hotels[0] if hotels else {"name": "local guesthouse", "area": destination}

    # Only use sightseeing days
    active_days = [d for d in day_schedule if d.get("usable_hours", 0) >= 2]

    system_prompt = f"""You are an expert local travel guide for {destination}, India.
Generate a detailed day-by-day itinerary using ONLY the hotels, activities, and data provided.
Never invent places, restaurants, or costs not in the context.
Always respect the remaining budget of ₹{budget_remaining:,}.
Travel style: {style}. Travelers: {num_travelers}.

Return ONLY a valid JSON object with this exact structure:
{{
  "meta": {{
    "source": "{source_city}",
    "destination": "{destination}",
    "transport_mode": "{state.get('transport_mode', 'Flight')}",
    "transport_detail": "{transport_detail}",
    "dates": "{state.get('travel_date', '')} to {state.get('return_date', '')}",
    "budget": {state.get('budget', 0)},
    "nights": {len(day_schedule) - 1},
    "hotel": "{hotel.get('name', '')}"
  }},
  "days": [
    {{
      "day_number": 1,
      "date": "Dec 20",
      "title": "Descriptive title for the day",
      "status": "arrival",
      "slots": [
        {{
          "time": "2:00 PM",
          "place": "Place name",
          "detail": "What to do and cost info",
          "food": "Dish at Restaurant · ₹amount or null"
        }}
      ],
      "local_tip": "One insider tip for the day",
      "estimated_spend": 1200
    }}
  ]
}}"""

    user_content = f"""
Hotel: {hotel.get('name')} in {hotel.get('area', destination)} at ₹{hotel.get('price_per_night', 800)}/night
Transport: {transport_detail}
Weather: {weather.get('condition', 'Pleasant')}, {weather.get('temp_c', 28)}°C — {weather.get('advisory', '')}
Activities available: {json.dumps([{{'name': a.get('name'), 'best_time': a.get('best_time', ''), 'food_nearby': a.get('food_nearby', ''), 'local_tip': a.get('local_tip', ''), 'est_cost': a.get('est_cost', 0)}} for a in enriched_activities[:6]])}
Day schedule: {json.dumps(active_days)}
Cost breakdown so far: {json.dumps(cost_breakdown)}
Remaining budget for food + misc: ₹{budget_remaining:,}
"""

    try:
        resp = _groq.chat.completions.create(
            model=_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            temperature=0.5,
            max_tokens=3000,
        )
        raw = resp.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        itinerary = json.loads(raw)
        return {"itinerary": itinerary}
    except Exception as e:
        return {"error": f"Itinerary generation failed: {str(e)}"}
