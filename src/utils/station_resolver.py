STATION_DB = {
    "patna":      {"code": "PNBE", "name": "Patna Junction",    "distance_km": 2,  "note": "Main station with broad gauge trains."},
    "bihar":      {"code": "PNBE", "name": "Patna Junction",    "distance_km": 45, "note": "Nearest major railhead."},
    "delhi":      {"code": "NDLS", "name": "New Delhi",         "distance_km": 5,  "note": "Rajdhani and express trains to most cities."},
    "mumbai":     {"code": "CSTM", "name": "Mumbai CST",        "distance_km": 3,  "note": "Central line hub."},
    "goa":        {"code": "MAO",  "name": "Madgaon Junction",  "distance_km": 35, "note": "Main Goa railhead; cabs to North Goa available."},
    "panaji":     {"code": "MAO",  "name": "Madgaon Junction",  "distance_km": 35, "note": "Main Goa railhead."},
    "bangalore":  {"code": "SBC",  "name": "Bangalore City Jn", "distance_km": 4,  "note": "Well connected."},
    "bengaluru":  {"code": "SBC",  "name": "Bangalore City Jn", "distance_km": 4,  "note": "Well connected."},
    "hyderabad":  {"code": "SC",   "name": "Secunderabad Jn",   "distance_km": 12, "note": "Main Hyderabad railhead."},
    "chennai":    {"code": "MAS",  "name": "Chennai Central",   "distance_km": 2,  "note": "East Coast and South India routes."},
    "kolkata":    {"code": "HWH",  "name": "Howrah Junction",   "distance_km": 8,  "note": "Eastern India hub."},
    "ahmedabad":  {"code": "ADI",  "name": "Ahmedabad Junction","distance_km": 3,  "note": "Western Railway zone."},
    "jaipur":     {"code": "JP",   "name": "Jaipur Junction",   "distance_km": 5,  "note": "NWR zone."},
    "lucknow":    {"code": "LKO",  "name": "Lucknow Charbagh",  "distance_km": 3,  "note": "Northern Railway zone."},
    "nagpur":     {"code": "NGP",  "name": "Nagpur Junction",   "distance_km": 4,  "note": "Central India hub."},
    "pune":       {"code": "PUNE", "name": "Pune Junction",     "distance_km": 3,  "note": "Central Railway zone."},
    "darbhanga":  {"code": "DBG",  "name": "Darbhanga Junction","distance_km": 2,  "note": "Limited express trains; connect to Patna for better options."},
}

def resolve_station(city: str) -> dict | None:
    key = city.strip().lower().split(",")[0].strip()
    if key in STATION_DB:
        return STATION_DB[key]
    for k, v in STATION_DB.items():
        if k in key or key in k:
            return v
    return None
