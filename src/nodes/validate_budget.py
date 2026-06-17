from src.graph.state import TravelState

def validate_budget_node(state: TravelState) -> dict:
    total   = state.get("total_cost", 0)
    budget  = state.get("budget", 0)
    replan  = state.get("replan_count", 0)

    if total > budget and replan < 3:
        overshoot = total - budget
        # Downgrade hotel cost by 20% per replan attempt
        new_hotel = int(state.get("hotel_cost", 0) * 0.80)
        # Trim activities by 15%
        new_activities = int(state.get("activities_cost", 0) * 0.85)

        new_total = (
            state.get("transport_cost", 0) +
            new_hotel +
            state.get("food_cost", 0) +
            new_activities +
            state.get("misc_cost", 0)
        )

        return {
            "hotel_cost":      new_hotel,
            "activities_cost": new_activities,
            "total_cost":      new_total,
            "budget_remaining": budget - new_total,
            "replan_count":    replan + 1,
        }

    return {}
