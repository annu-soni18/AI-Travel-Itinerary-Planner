from src.graph.state import TravelState

FOOD_PER_DAY = {"budget": 400, "mid-range": 800, "comfort": 1500}
MISC_PER_DAY = {"budget": 150, "mid-range": 300, "comfort": 500}

def estimate_costs_node(state: TravelState) -> dict:
    days   = state.get("effective_days", state.get("total_days", 3))
    style  = state.get("travel_style", "budget")

    food_cost  = FOOD_PER_DAY.get(style, 400)  * days * state.get("num_travelers", 1)
    misc_cost  = MISC_PER_DAY.get(style, 150)  * days

    transport_cost  = state.get("transport_cost",  0)
    hotel_cost      = state.get("hotel_cost",      0)
    activities_cost = state.get("activities_cost", 0)

    total = transport_cost + hotel_cost + food_cost + activities_cost + misc_cost

    return {
        "food_cost":       food_cost,
        "misc_cost":       misc_cost,
        "total_cost":      total,
        "budget_remaining": state["budget"] - total,
    }
