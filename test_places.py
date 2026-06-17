import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEOAPIFY_API_KEY")

lat = 32.7185614
lon = 74.8580917

url = (
    f"https://api.geoapify.com/v2/places"
    f"?categories=tourism.attraction,tourism.sights"
    f"&filter=circle:{lon},{lat},20000"
    f"&limit=20"
    f"&apiKey={API_KEY}"
)

r = requests.get(url)

print("Status:", r.status_code)

data = r.json()

if "features" in data:
    print("Places Found:", len(data["features"]))

    for place in data["features"][:20]:
        props = place["properties"]
        print("-", props.get("name", "Unknown"))
else:
    print(data)