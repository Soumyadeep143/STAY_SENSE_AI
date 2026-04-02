import pandas as pd
from pathlib import Path
from app.core.constants import DEFAULT_LOCATION


def _safety_data_path():
    root = Path(__file__).resolve().parents[3]
    return root / "data" / "raw" / "safety.csv"


def get_safety_data(intent: dict):
    location = intent.get("location", DEFAULT_LOCATION)

    try:
        df = pd.read_csv(_safety_data_path())
        row = df[df["area"].str.contains(location.split()[0], case=False)]

        if not row.empty:
            crime_rate = row.iloc[0]["crime_rate"]
            safety_score = {
                "low": 8,
                "medium": 6,
                "high": 3
            }.get(crime_rate, 7)

            return {
                "area": location,
                "crime_rate": crime_rate,
                "safety_score": safety_score
            }

    except Exception:
        pass

    return {
        "area": location,
        "crime_rate": "unknown",
        "safety_score": 7
    }
