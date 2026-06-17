from typing import TypedDict, Optional, List, Dict, Any

class TravelState(TypedDict):
    # ── Input ──
    source_city: str
    destination: str
    transport_mode: str          # "flight" | "train" | "bus"
    travel_start: str
    travel_end: str
    num_travelers: int
    budget: int
    travel_style: str            # "budget" | "mid-range" | "comfort"

    # ── Resolved ──
    source_code: Optional[str]   # airport/station code
    source_name: Optional[str]
    dest_code: Optional[str]
    total_days: int
    effective_days: int
    day_schedule: List[Dict]     # per-day availability objects

    # ── Fetched data ──
    transport_options: Optional[List[Dict]]
    selected_transport: Optional[Dict]
    hotels: Optional[List[Dict]]
    selected_hotel: Optional[Dict]
    activities: Optional[List[Dict]]
    weather: Optional[Dict]

    # ── Cost tracking ──
    transport_cost: int
    hotel_cost: int
    food_cost: int
    activities_cost: int
    misc_cost: int
    total_cost: int
    budget_remaining: int
    replan_count: int            # how many times budget loop ran

    # ── Output ──
    itinerary: Optional[Dict]
    eval_scores: Optional[Dict]
    error: Optional[str]
