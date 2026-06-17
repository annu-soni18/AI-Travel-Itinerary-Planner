import os
import requests
from dotenv import load_dotenv
from src.utils.geocoder import get_coords

load_dotenv()

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY", "")
OWM_KEY      = os.getenv("OPENWEATHER_API_KEY", "")

def fetch_weather_node(state: dict) -> dict:
    destination = state["destination"]
    coords      = get_coords(destination)

    # ── Try RapidAPI Weather API first ──
    if RAPIDAPI_KEY and coords:
        result = _fetch_rapidapi_weather(destination, coords)
        if result:
            return {"weather": result}

    # ── Fallback: OpenWeather ──
    if OWM_KEY and coords:
        result = _fetch_openweather(coords)
        if result:
            return {"weather": result}

    # ── Final fallback: static estimate ──
    return {"weather": _static_fallback(destination)}

def _fetch_rapidapi_weather(destination: str, coords: tuple) -> dict | None:
    lat, lon = coords
    try:
        r = requests.get(
            "https://weather-api167.p.rapidapi.com/api/weather/forecast",
            headers={
                "X-RapidAPI-Key":  RAPIDAPI_KEY,
                "X-RapidAPI-Host": "weather-api167.p.rapidapi.com",
                "Accept":          "application/json",
                "Content-Type":    "application/json",
            },
            params={
                "place": destination,
                "cnt":   "5",
                "units": "standard",  # Kelvin — we'll convert
                "type":  "three_hour",
                "mode":  "json",
                "lang":  "en",
            },
            timeout=8,
        )
        data = r.json()
        forecasts = data.get("list", [])
        if not forecasts:
            return None

        # Convert Kelvin to Celsius
        temps = [f["main"]["temp"] - 273.15 for f in forecasts if "main" in f]
        avg_temp  = round(sum(temps) / len(temps)) if temps else 30
        avg_rain  = round(sum(f.get("pop", 0) for f in forecasts) / len(forecasts) * 100)
        desc      = forecasts[0].get("weather", [{}])[0].get("description", "Pleasant").capitalize()

        return {
            "summary":     desc,
            "temp":        f"{avg_temp}°C",
            "rain_chance": f"{avg_rain}%",
            "source":      "RapidAPI Weather",
        }
    except Exception as e:
        print(f"RapidAPI Weather error: {e}")
        return None

def _fetch_openweather(coords: tuple) -> dict | None:
    lat, lon = coords
    try:
        r = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={
                "lat":   lat,
                "lon":   lon,
                "appid": OWM_KEY,
                "units": "metric",
                "cnt":   5,
            },
            timeout=6,
        )
        data      = r.json()
        forecasts = data.get("list", [])
        if not forecasts:
            return None

        avg_temp = round(sum(f["main"]["temp"] for f in forecasts) / len(forecasts))
        avg_rain = round(sum(f.get("pop", 0) for f in forecasts) / len(forecasts) * 100)
        desc     = forecasts[0]["weather"][0]["description"].capitalize()

        return {
            "summary":     desc,
            "temp":        f"{avg_temp}°C",
            "rain_chance": f"{avg_rain}%",
            "source":      "OpenWeather",
        }
    except Exception:
        return None

def _static_fallback(destination: str) -> dict:
    # Very rough seasonal estimates for Indian cities
    north_cities = ["delhi", "jammu", "chandigarh", "amritsar", "lucknow", "patna"]
    south_cities = ["goa", "bangalore", "chennai", "kochi", "hyderabad"]
    city = destination.lower()

    if any(c in city for c in north_cities):
        return {"summary": "Hot and humid", "temp": "38°C", "rain_chance": "20%", "source": "estimate"}
    elif any(c in city for c in south_cities):
        return {"summary": "Warm and partly cloudy", "temp": "32°C", "rain_chance": "35%", "source": "estimate"}
    else:
        return {"summary": "Pleasant", "temp": "30°C", "rain_chance": "15%", "source": "estimate"}