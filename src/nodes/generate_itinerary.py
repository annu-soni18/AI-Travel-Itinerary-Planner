import os
import json
from dotenv import load_dotenv
from groq import Groq
from src.graph.state import TravelState

load_dotenv()


def generate_itinerary_node(state: TravelState) -> dict:
    client = Groq(api_key=os.getenv("GROQ_API_KEY", ""))

    day_schedule  = state.get("day_schedule", [])
    activities    = state.get("activities", [])
    hotel         = state.get("selected_hotel", {})
    transport     = state.get("selected_transport", {})
    weather       = state.get("weather", {})
    food_budget   = state.get("food_cost", 0)
    days          = len(day_schedule)

    # ── Hard stop if no activities ──
    if not activities:
        return {"itinerary": None, "error": "No attractions found for this destination."}

    # ── Pre-allocate attractions in Python ──
    # Arrival/departure days get 1 slot, full days get 2
    selected = activities[: max(days * 2, 10)]
    day_plan = []
    idx = 0
    for d in range(days):
        slots = 1 if d == 0 or d == days - 1 else 2
        places = []
        for _ in range(slots):
            if idx < len(selected):
                places.append(selected[idx])
                idx += 1
        day_plan.append(places)

    allocated_days = ""
    for i, places in enumerate(day_plan, start=1):
        allocated_days += f"\nDay {i}:\n"
        for p in places:
            allocated_days += f"  - {p['name']} | type: {p.get('type','Attraction')}\n"

    schedule_list = "\n".join(
        f"Day {d['day_number']} ({d['date']}): {d['status']} — "
        f"{d['usable_hours']}h available. {d['note']}"
        for d in day_schedule
    )

    destination = state["destination"]

    # ── System prompt ──
    system_prompt = f"""You are a seasoned local travel guide for {destination} writing a detailed itinerary.

ABSOLUTE RULES — violating any of these is unacceptable:
1. Use ONLY the attraction names listed under "Pre-selected attractions". Copy them verbatim.
2. NEVER invent, rename, or substitute any attraction. If the list says "Fort Aguada" write "Fort Aguada".
3. NEVER write "Explore local landmarks", "Local Market", "City Center" or any generic placeholder.
4. Each attraction appears EXACTLY once across the entire itinerary.
5. Return ONLY valid JSON — no markdown fences, no explanation, no text outside the JSON.

FOOD RULES:
- Every food recommendation must be a REAL dish specific to {destination} or the region.
- Include a specific restaurant name or street/area where it is available.
- Format: "Dish name at Restaurant Name · Rs XXX"
- For Goa: Fish Curry, Prawn Balchao, Bebinca, Feni
- For Delhi: Chole Bhature, Nihari, Paratha, Butter Chicken
- For Rajasthan: Dal Baati Churma, Laal Maas, Kachori, Ghewar
- For Kerala: Appam, Fish Molee, Puttu, Toddy
- For Mumbai: Vada Pav, Pav Bhaji, Misal, Modak
- For other cities: use authentic regional cuisine, never generic "thali at local restaurant"

TIP RULES:
- Every tip must be hyperlocal and specific to {destination}.
- Include real practical advice: best time to visit a specific place, hidden entrances, local transport hacks, seasonal warnings.
- NEVER write generic tips like "stay hydrated", "wear comfortable shoes", "respect local customs".

DETAIL RULES:
- Each place detail must mention: what makes it architecturally/historically/naturally unique + what the visitor should specifically do there.
- Write in vivid present tense. Example: "Built in 1612 by Portuguese, Fort Aguada sits at the confluence of the Mandovi river and the Arabian Sea — climb to the lighthouse for a panoramic sunset view."
- Never write "is special because"."""

    # ── User prompt ──
    user_prompt = f"""Plan a {days}-day {state.get('travel_style','budget')} trip.

ROUTE: {state['source_city']} → {destination}
TRANSPORT: {transport.get('label','')}
HOTEL: {hotel.get('name','Budget Stay')} · Rs {hotel.get('cost_per_night','')} per night
WEATHER: {weather.get('summary','Pleasant')} · {weather.get('temp','N/A')} · Rain: {weather.get('rain_chance','N/A')}
FOOD BUDGET: Rs {food_budget} total

PRE-SELECTED ATTRACTIONS (use these exact names, in this order):
{allocated_days}

DAY AVAILABILITY:
{schedule_list}

YOUR TASK:
For each day write:
1. An evocative 4-word day title (not "Day 1 in {destination}")
2. For each attraction: time slot + vivid specific description + food recommendation
3. One hyperlocal insider tip

RETURN THIS EXACT JSON STRUCTURE:
{{
  "meta": {{
    "source": "{state['source_city']}",
    "destination": "{destination}",
    "dates": "{state['travel_start']} to {state['travel_end']}"
  }},
  "days": [
    {{
      "day_number": 1,
      "date": "Jun 19",
      "title": "Four Word Evocative Title",
      "slots": [
        {{
          "time": "2:00 PM",
          "place": "Exact Attraction Name From List",
          "detail": "Vivid specific description of what makes this place unique and what to do there",
          "food": "Specific Dish at Specific Restaurant · Rs XXX"
        }}
      ],
      "tip": "Hyperlocal insider tip specific to this destination"
    }}
  ]
}}"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=3500,
        )

        raw = response.choices[0].message.content.strip()
        if "```" in raw:
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        raw = raw.strip()

        itinerary = json.loads(raw)
        return {"itinerary": itinerary, "error": None}

    except json.JSONDecodeError as e:
        print("JSON PARSE ERROR:", e)
        print("RAW:", raw[:300])
        return {"itinerary": None, "error": f"JSON parse error: {e}"}

    except Exception as e:
        print("GROQ ERROR:", e)
        return {"itinerary": None, "error": str(e)}