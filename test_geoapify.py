import requests
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GEOAPIFY_API_KEY")

url = f"https://api.geoapify.com/v1/geocode/search?text=Jammu&apiKey={API_KEY}"

r = requests.get(url)

print("Status:", r.status_code)
print(r.text[:1000])