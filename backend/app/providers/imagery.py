"""Licensed imagery from Wikimedia Commons.

Every image here was downloaded from Commons under CC BY, CC BY-SA, CC0 or a
public-domain mark, resized and centre-cropped, and stored with its author,
licence name, licence URL and the Commons file page. The product renders an image
only when all four fields are present.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "budget" / "imagery.json"
ALLOWED_LICENCES = ("cc by", "cc by-sa", "cc0", "public domain")
REQUIRED_CREDIT = ("author", "licence", "licence_url", "file_page", "source")


@lru_cache(maxsize=1)
def load_imagery() -> dict:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    for key, image_record in data["images"].items():
        credit = image_record.get("credit", {})
        missing = [field for field in REQUIRED_CREDIT if not credit.get(field)]
        if missing:
            raise ValueError(f"image {key} is missing credit fields: {', '.join(missing)}")
        if not any(credit["licence"].lower().startswith(allowed) for allowed in ALLOWED_LICENCES):
            raise ValueError(f"image {key} carries a licence outside the allowed set: {credit['licence']}")
    return data


def image(key: str | None, *, role: str = "illustration", label: str | None = None) -> dict | None:
    """A renderable image record, or None. Never returns an image without credit."""
    if not key:
        return None
    data = load_imagery()
    record = data["images"].get(key)
    if not record:
        return None
    widths = record["widths"]
    widest = max(widths)
    return {
        "key": key,
        "role": role,
        "kind": record["kind"],
        "subject": record["subject"],
        "caption": record["caption"],
        "label": label,
        "width": widest,
        "height": round(widest / record["aspect"]),
        "src": f"/places/{key}-{widest}.webp",
        "srcset": ", ".join(f"/places/{key}-{width}.webp {width}w" for width in sorted(widths)),
        "credit": dict(record["credit"]),
    }


def destination_image(destination_id: str, *, role: str = "destination") -> dict | None:
    return image(load_imagery()["by_destination"].get(destination_id), role=role,
                 label="Photograph of the destination")


def mode_image(mode: str) -> dict | None:
    """A photograph of the mode of transport, never of the service being priced."""
    primary = str(mode).split("+")[0]
    key = load_imagery().get("by_mode", {}).get(primary)
    return image(key, role="mode", label="Illustrative of the mode, not this service")


def dish_image(destination_id: str) -> dict | None:
    """A photograph of a regional dish, never of a restaurant's own plate."""
    key = load_imagery().get("by_dish", {}).get(destination_id)
    return image(key, role="dish", label="Illustrative of the dish, not a restaurant plate")


def stay_category_image(destination_id: str) -> dict | None:
    """A photograph of the kind of room the rate buys, never of the listed property."""
    key = load_imagery().get("by_stay", {}).get(destination_id)
    return image(key, role="category", label="Illustrative of the category, not this property")


def area_image(destination_id: str) -> dict | None:
    """A licensed photograph of the area, used where a property photo would go."""
    data = load_imagery()
    key = data.get("by_area", {}).get(destination_id) or data["by_destination"].get(destination_id)
    return image(key, role="area", label="Area photograph, not the property")


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")


def city_image(city_name: str) -> dict | None:
    """A licensed photograph of the city itself, never of a property or a rate."""
    key = load_imagery().get("by_city", {}).get(_slug(city_name))
    return image(key, role="city", label="Photograph of the city, not of any property or price")


def sightseeing_image(sightseeing_id: str) -> dict | None:
    return image(load_imagery()["by_sightseeing"].get(sightseeing_id), role="attraction")


def all_credits() -> list[dict]:
    """The licence list the page and the API both publish."""
    rows = []
    for key, record in load_imagery()["images"].items():
        rows.append({"key": key, "subject": record["subject"], **record["credit"]})
    return sorted(rows, key=lambda row: row["key"])
