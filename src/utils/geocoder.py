import os
import requests
from dotenv import load_dotenv

load_dotenv()

GEOAPIFY_KEY = os.getenv("GEOAPIFY_API_KEY", "")
_cache = {}

def get_coords(city: str) -> tuple | None:
    key = city.strip().lower()
    if key in _cache:
        return _cache[key]

    # ── Primary: Geoapify ──
    if GEOAPIFY_KEY:
        try:
            r = requests.get(
                "https://api.geoapify.com/v1/geocode/search",
                params={
                    "text":   city,
                    "apiKey": GEOAPIFY_KEY,
                    "limit":  1,
                    "lang":   "en",
                },
                timeout=6,
            )
            features = r.json().get("features", [])
            if features:
                lon, lat = features[0]["geometry"]["coordinates"]
                _cache[key] = (lat, lon)
                return (lat, lon)
        except Exception as e:
            print(f"Geoapify error: {e}")

    # ── Fallback: Nominatim (no key needed) ──
    try:
        from geopy.geocoders import Nominatim
        from geopy.exc import GeocoderTimedOut
        geocoder = Nominatim(user_agent="pathwise-travel-planner")
        loc = geocoder.geocode(city, timeout=6)
        if loc:
            coords = (loc.latitude, loc.longitude)
            _cache[key] = coords
            return coords
    except Exception as e:
        print(f"Nominatim fallback error: {e}")

    return None