import json
from pathlib import Path
from app.core.constants import DEFAULT_LOCATION


def _language_metadata_path():
    root = Path(__file__).resolve().parents[3]
    return root / "data" / "metadata" / "language.json"


def get_languages(intent: dict):
    location = intent.get("location", DEFAULT_LOCATION)

    try:
        with open(_language_metadata_path()) as f:
            data = json.load(f)

        for city, langs in data.items():
            if city.lower() in location.lower():
                return langs

    except Exception:
        pass

    return ["English"]
