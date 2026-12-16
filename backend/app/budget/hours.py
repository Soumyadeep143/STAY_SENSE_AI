"""Opening hours, read from the same Wikivoyage page the cost record cites.

A sight either has an hours string the listing publishes, or it is marked as not
published. Nothing is inferred from a plausible-looking timetable.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/budget/opening-hours.json"

NOT_PUBLISHED = (
    "Opening hours are not published in the source we read, so this plan does not claim one. "
    "Check the site's own page before you travel."
)


@lru_cache(maxsize=1)
def load_hours() -> dict[str, dict]:
    if not DATA.exists():
        return {}
    return json.loads(DATA.read_text()).get("hours", {})


def hours_for(destination_id: str, sight_id: str) -> dict | None:
    entry = load_hours().get(f"{destination_id}:{sight_id}")
    if not entry:
        return None
    return entry


def hours_line(destination_id: str, sight_id: str) -> dict:
    """What the plan may say about hours: the listed text, or the gap, never a guess."""
    entry = hours_for(destination_id, sight_id)
    if entry and entry.get("hours_status") == "published" and entry.get("hours"):
        text = entry["hours"].strip()
        short = text if len(text) <= 90 else text.split(". ")[0].rstrip(".") + "."
        return {
            "hours_status": "published",
            "hours": short,
            "hours_listed_as": entry.get("listed_as") or "",
            "hours_source": entry.get("source"),
            "hours_note": None,
        }
    return {
        "hours_status": "not_published",
        "hours": None,
        "hours_listed_as": (entry or {}).get("listed_as") or "",
        "hours_source": (entry or {}).get("source"),
        "hours_note": NOT_PUBLISHED,
    }
