import requests
import pandas as pd
from app.core.constants import DEFAULT_LOCATION
from app.core.config import settings
from app.utils.fallback import load_hotels_fallback


def get_hotels(intent: dict):
    location = intent.get("location", DEFAULT_LOCATION)

    try:
        url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
        params = {
            "query": f"hotels near {location}",
            "key": settings.GOOGLE_API_KEY
        }

        res = requests.get(url, params=params, timeout=10).json()
        hotels = []

        for place in res.get("results", [])[:5]:
            hotels.append({
                "name": place.get("name"),
                "rating": place.get("rating", 4),
                "address": place.get("formatted_address"),
                "price": 2000
            })

        if hotels:
            return hotels

    except Exception:
        pass

    df = load_hotels_fallback()
    return df.to_dict(orient="records")
