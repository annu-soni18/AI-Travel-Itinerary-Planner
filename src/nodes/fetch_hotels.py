import os
from amadeus import Client, ResponseError
from src.graph.state import TravelState
from src.utils.airport_resolver import resolve_airport

amadeus = Client(
    client_id=os.getenv("AMADEUS_CLIENT_ID", ""),
    client_secret=os.getenv("AMADEUS_CLIENT_SECRET", "")
)

STYLE_BUDGET_MAP = {
    "budget":    (500,  1500),
    "mid-range": (1500, 4000),
    "comfort":   (4000, 12000),
}

def fetch_hotels_node(state: TravelState) -> dict:
    nights          = state.get("effective_days", state.get("total_days", 3))
    budget_per_night = state.get("budget_remaining", 0) // max(nights, 1) // 3
    style_min, style_max = STYLE_BUDGET_MAP.get(state["travel_style"], (500, 1500))

    # If budget math gives less than style floor, force budget tier
    max_per_night = min(budget_per_night, style_max)
    max_per_night = max(max_per_night, style_min)

    dest_airport = resolve_airport(state["destination"])
    if not dest_airport:
        return _fallback_hotel(state, nights, max_per_night)

    try:
        # Step 1: get hotel list by city
        hotels_response = amadeus.reference_data.locations.hotels.by_city.get(
            cityCode=dest_airport["code"]
        )
        hotel_ids = [h["hotelId"] for h in hotels_response.data[:20]]

        # Step 2: get offers for those hotels
        offers_response = amadeus.shopping.hotel_offers_search.get(
            hotelIds=",".join(hotel_ids[:10]),
            checkInDate=state["travel_start"],
            checkOutDate=state["travel_end"],
            adults=state["num_travelers"],
            currency="INR",
            bestRateOnly=True
        )
        offers = offers_response.data
        if not offers:
            return _fallback_hotel(state, nights, max_per_night)

        # Filter by per-night budget
        filtered = [
            o for o in offers
            if float(o["offers"][0]["price"]["total"]) / nights <= max_per_night
        ]
        if not filtered:
            filtered = offers  # relax filter if nothing fits

        best = min(filtered, key=lambda x: float(x["offers"][0]["price"]["total"]))
        total_cost = int(float(best["offers"][0]["price"]["total"]))

        return {
            "hotels":        offers[:3],
            "selected_hotel": {
                "name":         best["hotel"]["name"],
                "rating":       best["hotel"].get("rating", ""),
                "cost_total":   total_cost,
                "cost_per_night": total_cost // nights,
            },
            "hotel_cost":      total_cost,
            "budget_remaining": state.get("budget_remaining", state["budget"]) - total_cost,
        }

    except ResponseError:
        return _fallback_hotel(state, nights, max_per_night)

def _fallback_hotel(state, nights, max_per_night):
    estimated = max_per_night * nights
    return {
        "selected_hotel": {
            "name":           "Budget stay (estimated)",
            "cost_per_night": max_per_night,
            "cost_total":     estimated,
        },
        "hotel_cost":      estimated,
        "budget_remaining": state.get("budget_remaining", state["budget"]) - estimated,
    }
