# backend/app/utils/fallback.py

import pandas as pd
from pathlib import Path


def _data_file_path(filename: str):
    root = Path(__file__).resolve().parents[2]
    return root / "data" / "raw" / filename


def load_hotels_fallback():
    return pd.read_csv(_data_file_path("hotels.csv"))


def load_reviews_fallback():
    df = pd.read_csv(_data_file_path("reviews.csv"))
    return df.to_dict(orient="records")