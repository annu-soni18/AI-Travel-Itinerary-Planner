from langgraph.graph import StateGraph, END
from src.graph.state import TravelState
from src.nodes.init_state import init_state_node
from src.nodes.fetch_transport import fetch_transport_node
from src.nodes.fetch_hotels import fetch_hotels_node
from src.nodes.fetch_weather import fetch_weather_node
from src.nodes.fetch_activities import fetch_activities_node
from src.nodes.estimate_costs import estimate_costs_node
from src.nodes.validate_budget import validate_budget_node
from src.nodes.generate_itinerary import generate_itinerary_node
from src.nodes.run_evals import run_evals_node

def route_budget(state: TravelState) -> str:
    if state.get("replan_count", 0) >= 3:
        return "generate"
    if state.get("total_cost", 0) > state.get("budget", 0):
        return "replan"
    return "generate"

def build_graph():
    g = StateGraph(TravelState)

    g.add_node("init",             init_state_node)
    g.add_node("fetch_transport",  fetch_transport_node)
    g.add_node("fetch_hotels",     fetch_hotels_node)
    g.add_node("fetch_weather",    fetch_weather_node)
    g.add_node("fetch_activities", fetch_activities_node)
    g.add_node("estimate_costs",   estimate_costs_node)
    g.add_node("validate_budget",  validate_budget_node)
    g.add_node("generate",         generate_itinerary_node)
    g.add_node("run_evals",        run_evals_node)

    g.set_entry_point("init")
    g.add_edge("init",             "fetch_transport")
    g.add_edge("fetch_transport",  "fetch_hotels")
    g.add_edge("fetch_hotels",     "fetch_weather")
    g.add_edge("fetch_weather",    "fetch_activities")
    g.add_edge("fetch_activities", "estimate_costs")
    g.add_edge("estimate_costs",   "validate_budget")

    # Replan only adjusts hotels — activities are preserved via cache
    g.add_conditional_edges("validate_budget", route_budget, {
        "replan":   "fetch_hotels",
        "generate": "generate",
    })

    g.add_edge("generate",  "run_evals")
    g.add_edge("run_evals", END)

    return g.compile()

_graph = None

def run_travel_graph(inputs: dict) -> dict:
    global _graph
    if _graph is None:
        _graph = build_graph()

    try:
        result = _graph.invoke({
            **inputs,
            "replan_count":     0,
            "transport_cost":   0,
            "hotel_cost":       0,
            "food_cost":        0,
            "activities_cost":  0,
            "misc_cost":        0,
            "total_cost":       0,
            "budget_remaining": inputs.get("budget", 0),
        })

        print("=== GRAPH RESULT KEYS ===", list(result.keys()))
        print("=== ITINERARY ===", result.get("itinerary") is not None)
        print("=== ERROR ===", result.get("error"))
        print("=== TRANSPORT ===", result.get("selected_transport"))
        print("=== TOTAL COST ===", result.get("total_cost"))

        itinerary = result.get("itinerary")
        if not itinerary:
            return None

        return {
            "itinerary": itinerary,
            "meta": {
                "source":          result.get("source_city"),
                "destination":     result.get("destination"),
                "dates":           f"{inputs['travel_start']} – {inputs['travel_end']}",
                "transport_mode":  result.get("transport_mode"),
                "transport_icon":  "✈" if result.get("transport_mode") == "flight" else "🚆",
                "transport_label": result.get("selected_transport", {}).get("label", ""),
                "nights":          result.get("effective_days", 0),
                "budget":          result.get("budget"),
                "total_cost":      result.get("total_cost"),
                "costs": {
                    "transport":  result.get("transport_cost"),
                    "hotel":      result.get("hotel_cost"),
                    "food":       result.get("food_cost"),
                    "activities": result.get("activities_cost"),
                    "misc":       result.get("misc_cost"),
                },
                "eval_scores": result.get("eval_scores"),
            }
        }

    except Exception as e:
        import traceback
        print("=== GRAPH EXCEPTION ===")
        traceback.print_exc()
        return None