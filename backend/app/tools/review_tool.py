# backend/app/tools/review_tool.py

import pandas as pd
from pathlib import Path
from app.utils.fallback import load_reviews_fallback


def _reviews_data_path():
    root = Path(__file__).resolve().parents[3]
    return root / "data" / "raw" / "reviews.csv"


def get_reviews(intent: dict):
    try:
        df = pd.read_csv(_reviews_data_path())
        return df.to_dict(orient="records")

    except Exception:
        return load_reviews_fallback()