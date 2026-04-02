import requests
from app.core.constants import DEFAULT_LOCATION


def get_geo_data(intent: dict):
    location = intent.get("location", DEFAULT_LOCATION)

    try:
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            "q": location,
            "format": "json",
            "limit": 1
        }

        res = requests.get(url, params=params, timeout=10).json()

        if res:
            lat = res[0].get("lat")
            lon = res[0].get("lon")

            return {
                "latitude": lat,
                "longitude": lon,
                "nearby": ["metro", "hospital", "police station"]
            }

    except Exception:
        pass

    return {
        "latitude": None,
        "longitude": None,
        "nearby": []
    }
