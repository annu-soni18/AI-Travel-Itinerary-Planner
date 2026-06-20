import re
import requests

WIKI_HEADERS = {"User-Agent": "pathwise-travel-planner/1.0"}

PLACE_KEYWORDS = [
    "fort", "palace", "mahal", "museum", "temple", "mandir", "church",
    "mosque", "masjid", "gurudwara", "garden", "bagh", "lake", "talab",
    "beach", "waterfall", "falls", "cave", "sanctuary", "park", "market",
    "bazaar", "chowk", "monument", "memorial", "tower", "gate", "darwaza",
    "haveli", "kund", "baoli", "stepwell", "observatory", "jantar",
    "shrine", "dargah", "ashram", "ghat", "island", "hill", "peak",
]

TYPE_MAP = {
    "fort": "Historic Site", "palace": "Historic Site", "mahal": "Historic Site",
    "haveli": "Historic Site", "gate": "Historic Site", "darwaza": "Historic Site",
    "tower": "Historic Site", "monument": "Historic Site", "memorial": "Historic Site",
    "ruins": "Historic Site", "observatory": "Historic Site", "jantar": "Historic Site",
    "museum": "Museum", "gallery": "Museum",
    "temple": "Religious Site", "mandir": "Religious Site", "church": "Religious Site",
    "mosque": "Religious Site", "masjid": "Religious Site", "shrine": "Religious Site",
    "dargah": "Religious Site", "gurudwara": "Religious Site", "ashram": "Religious Site",
    "garden": "Park & Nature", "bagh": "Park & Nature", "park": "Park & Nature",
    "sanctuary": "Park & Nature", "zoo": "Park & Nature",
    "lake": "Nature", "talab": "Nature", "beach": "Nature", "waterfall": "Nature",
    "falls": "Nature", "cave": "Nature", "ghat": "Nature", "kund": "Nature",
    "baoli": "Nature", "stepwell": "Nature", "island": "Nature", "hill": "Nature",
    "market": "Market", "bazaar": "Market", "chowk": "Market",
}

SKIP_WORDS = {
    "india", "rajasthan", "gujarat", "maharashtra", "karnataka", "kerala",
    "goa", "delhi", "north india", "south india", "east india", "west india",
    "the fort", "the palace", "the temple", "the museum", "the garden",
    "the lake", "the market", "old city", "new city", "city center",
    "north goa", "south goa", "panaji", "margao", "mapusa", "vasco da gama",
    "dabolim", "bardez", "pernem", "fatorda", "chandor", "colvale",
    "azulejo", "portuguese empire", "mormugao",
}

# Ambiguous region names → actual tourist city.
# Without this, "Kashmir" pulls Wikipedia's general regional page, which
# includes Pakistan-administered areas like Deosai National Park that are
# not reachable from an Indian-side itinerary.
REGION_TO_CITY = {
    "kashmir":          "Srinagar",
    "ladakh":           "Leh",
    "himachal":         "Shimla",
    "uttarakhand":      "Dehradun",
    "north east india": "Guwahati",
    "northeast india":  "Guwahati",
    "sikkim":           "Gangtok",
    "andaman":          "Port Blair",
    "lakshadweep":      "Kavaratti",
}

def _normalize_destination(city: str) -> str:
    key = city.strip().lower()
    return REGION_TO_CITY.get(key, city)

# Module-level cache so repeated calls return immediately
_activity_cache: dict = {}

def fetch_activities_node(state: dict) -> dict:
    destination = _normalize_destination(state["destination"])
    style       = state.get("travel_style", "budget")
    days        = state.get("effective_days", 3)

    # ── Return cached result if already fetched this session ──
    cache_key = destination.lower()
    if cache_key in _activity_cache:
        print(f"=== ACTIVITIES for {destination} (cached: {len(_activity_cache[cache_key])} found) ===")
        activities = _activity_cache[cache_key]
    else:
        activities = _fetch_attractions(destination)
        _activity_cache[cache_key] = activities
        print(f"\n=== ACTIVITIES for {destination} ({len(activities)} found) ===")
        for a in activities:
            print(f"  [{a['type']}] {a['name']}")

    cost_per = {"budget": 200, "mid-range": 400, "comfort": 700}
    total    = cost_per.get(style, 200) * min(len(activities), days * 2)

    return {"activities": activities[:12], "activities_cost": total}

def _fetch_attractions(city: str) -> list:
    pages_to_try = [
        f"Tourism in {city}",
        f"Tourist attractions in {city}",
        f"List of tourist attractions in {city}",
        f"Places of interest in {city}",
        city,
    ]

    all_names = []
    seen      = set()

    for title in pages_to_try:
        if not _page_exists(title):
            continue
        print(f"Trying: {title}")

        names = _extract_from_sections(title, city)
        if len(names) < 5:
            names += _extract_from_text(title, city)

        for n in names:
            if n["name"].lower() not in seen:
                seen.add(n["name"].lower())
                all_names.append(n)

        if len(all_names) >= 10:
            break

    # Ensure diversity — max 3 per type
    type_count = {}
    result     = []
    for a in all_names:
        t = a["type"]
        if type_count.get(t, 0) < 3:
            result.append(a)
            type_count[t] = type_count.get(t, 0) + 1
        if len(result) >= 12:
            break

    return result

def _extract_from_sections(page_title: str, city: str) -> list:
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php",
            params={"action":"parse","page":page_title,"prop":"sections","format":"json"},
            headers=WIKI_HEADERS, timeout=8)
        sections = r.json().get("parse",{}).get("sections",[])
        if not sections:
            return []

        results = []
        for sec in sections:
            sec_line = sec["line"].lower()
            if not any(k in sec_line for k in PLACE_KEYWORDS + ["attraction","places","sight","visit","heritage"]):
                continue
            links = _get_section_links(page_title, sec["index"])
            for link in links:
                name = _clean(link)
                if _is_valid(name, city):
                    results.append({"name": name, "type": _guess_type(name), "source": "wikipedia_section"})
        return results
    except Exception:
        return []

def _extract_from_text(page_title: str, city: str) -> list:
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php",
            params={"action":"query","titles":page_title,"prop":"extracts",
                    "explaintext":True,"format":"json"},
            headers=WIKI_HEADERS, timeout=8)
        pages = r.json().get("query",{}).get("pages",{})
        text  = next(iter(pages.values())).get("extract","")
        if not text:
            return []

        results    = []
        seen_local = set()

        for line in text.split("\n"):
            line = line.strip()
            if not line or len(line) > 80:
                continue
            if not any(k in line.lower() for k in PLACE_KEYWORDS):
                continue
            name = _clean(line)
            if _is_valid(name, city) and name.lower() not in seen_local:
                seen_local.add(name.lower())
                results.append({"name": name, "type": _guess_type(name), "source": "wikipedia_text"})

        pattern = r'([A-Z][A-Za-z\s]{2,45}(?:' + '|'.join([
            'Fort','Palace','Mahal','Museum','Temple','Mandir','Church',
            'Mosque','Garden','Bagh','Lake','Beach','Waterfall','Falls',
            'Cave','Park','Market','Bazaar','Chowk','Monument','Memorial',
            'Tower','Gate','Darwaza','Haveli','Sanctuary','Observatory',
            'Shrine','Dargah','Ghat','Stepwell','Baoli'
        ]) + r'))'
        for match in re.findall(pattern, text):
            name = _clean(match)
            if _is_valid(name, city) and name.lower() not in seen_local:
                seen_local.add(name.lower())
                results.append({"name": name, "type": _guess_type(name), "source": "wikipedia_regex"})

        return results
    except Exception as e:
        print(f"Text extraction error: {e}")
        return []

def _get_section_links(page_title: str, section_index: str) -> list:
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php",
            params={"action":"parse","page":page_title,"prop":"wikitext",
                    "section":section_index,"format":"json"},
            headers=WIKI_HEADERS, timeout=8)
        wikitext = r.json().get("parse",{}).get("wikitext",{}).get("*","")
        links    = re.findall(r'\[\[([^\|\]#]+)(?:\|[^\]]+)?\]\]', wikitext)
        return [l.strip() for l in links
                if not l.startswith(("File:","Category:","Image:","Template:"))]
    except Exception:
        return []

def _page_exists(title: str) -> bool:
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php",
            params={"action":"query","titles":title,"format":"json"},
            headers=WIKI_HEADERS, timeout=6)
        pages = r.json().get("query",{}).get("pages",{})
        return "-1" not in pages
    except Exception:
        return False

def _is_valid(name: str, city: str) -> bool:
    if not name or len(name) < 5 or len(name) > 65:
        return False
    nl = name.lower()
    if nl in SKIP_WORDS:
        return False
    if nl == city.lower():
        return False
    if name.lower().startswith("list of"):
        return False
    if not name[0].isupper():
        return False
    return any(k in nl for k in PLACE_KEYWORDS)

def _clean(text: str) -> str:
    text = re.sub(r'\s*\([^)]*\)', '', text)
    text = re.sub(r'\[.*?\]', '', text)
    text = text.replace("_"," ").strip()
    text = text.rstrip(".,;:-–").strip()
    return text

def _guess_type(name: str) -> str:
    nl = name.lower()
    for keyword, ptype in TYPE_MAP.items():
        if keyword in nl:
            return ptype
    return "Attraction"