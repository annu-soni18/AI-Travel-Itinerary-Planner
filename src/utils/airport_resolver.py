# Maps Indian cities → nearest airport with metadata
# Covers tier-1, tier-2, and common tier-3 cities

AIRPORT_DB = {
    # Tier 1
    "delhi": {"code": "DEL", "name": "Indira Gandhi International", "distance_km": 20, "note": "Direct flights to most Indian cities."},
    "mumbai": {"code": "BOM", "name": "Chhatrapati Shivaji Maharaj International", "distance_km": 25, "note": "Largest hub, wide connectivity."},
    "bangalore": {"code": "BLR", "name": "Kempegowda International", "distance_km": 35, "note": "Well connected to Goa and metros."},
    "bengaluru": {"code": "BLR", "name": "Kempegowda International", "distance_km": 35, "note": "Well connected to Goa and metros."},
    "hyderabad": {"code": "HYD", "name": "Rajiv Gandhi International", "distance_km": 22, "note": "Good connectivity to coastal cities."},
    "chennai": {"code": "MAA", "name": "Chennai International", "distance_km": 16, "note": "Direct flights to Goa and metros."},
    "kolkata": {"code": "CCU", "name": "Netaji Subhas Chandra Bose International", "distance_km": 17, "note": "Direct flights available."},
    # Tier 2
    "patna": {"code": "PAT", "name": "Jay Prakash Narayan International", "distance_km": 8,  "note": "No direct Goa flights; layover via Mumbai or Delhi."},
    "lucknow": {"code": "LKO", "name": "Chaudhary Charan Singh International", "distance_km": 14, "note": "Some direct Goa flights in season."},
    "jaipur": {"code": "JAI", "name": "Jaipur International", "distance_km": 12, "note": "Seasonal direct Goa flights."},
    "ahmedabad": {"code": "AMD", "name": "Sardar Vallabhbhai Patel International", "distance_km": 10, "note": "Direct Goa flights available."},
    "pune": {"code": "PNQ", "name": "Pune International", "distance_km": 10, "note": "Frequent direct Goa flights."},
    "kochi": {"code": "COK", "name": "Cochin International", "distance_km": 25, "note": "Direct Goa flights available."},
    "guwahati": {"code": "GAU", "name": "Lokpriya Gopinath Bordoloi International", "distance_km": 22, "note": "Via Kolkata or Delhi to Goa."},
    "bhubaneswar": {"code": "BBI", "name": "Biju Patnaik International", "distance_km": 5, "note": "Connecting flights via Hyderabad."},
    "chandigarh": {"code": "IXC", "name": "Chandigarh International", "distance_km": 15, "note": "Via Delhi to Goa."},
    "nagpur": {"code": "NAG", "name": "Dr. Babasaheb Ambedkar International", "distance_km": 8, "note": "Direct Goa flights sometimes available."},
    "indore": {"code": "IDR", "name": "Devi Ahilyabai Holkar International", "distance_km": 12, "note": "Via Mumbai to most destinations."},
    # Goa (destination)
    "goa": {"code": "GOI", "name": "Goa International (Dabolim)", "distance_km": 30, "note": "Main Goa airport."},
    "panaji": {"code": "GOI", "name": "Goa International (Dabolim)", "distance_km": 30, "note": "Main Goa airport."},
    # Bihar cities → Patna
    "bihar": {"code": "PAT", "name": "Jay Prakash Narayan International", "distance_km": 45, "note": "Nearest major airport; no direct Goa flights."},
    "darbhanga": {"code": "DBR", "name": "Darbhanga Airport", "distance_km": 12, "note": "Limited connectivity. Patna (PAT) may have better options."},
    "muzaffarpur": {"code": "PAT", "name": "Jay Prakash Narayan International (Patna)", "distance_km": 70, "note": "No airport in Muzaffarpur; use Patna."},
    "gaya": {"code": "GAY", "name": "Gaya International", "distance_km": 10, "note": "Limited routes; Patna may be preferable."},
}

def resolve_airport(city: str) -> dict | None:
    key = city.strip().lower().split(",")[0].strip()
    # Direct lookup
    if key in AIRPORT_DB:
        return AIRPORT_DB[key]
    # Partial match
    for k, v in AIRPORT_DB.items():
        if k in key or key in k:
            return v
    return None
