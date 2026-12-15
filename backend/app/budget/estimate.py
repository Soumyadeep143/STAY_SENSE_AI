"""A country-level estimate for a city that has no cost record of its own.

Every number here is a documented Indian figure multiplied by a published country
price index. Nothing is invented, and nothing is presented as a city fare:

* the Indian figures come from the same dated cost records the India engine uses
  (stay, food, local transport, sightseeing), kept as their published low and
  high ends;
* the index comes from the World Bank (PPP conversion factor over the official
  exchange rate), indexed to India, with its year;
* international transport is **not** estimated. There is no fare source for it,
  so the answer says so instead of adding a guess.

The result is labelled ``country_estimate`` on every line and carries the tier.
"""

from __future__ import annotations

from typing import Any

from . import catalog, engine

TIER = 2
STATUS = "country_estimate"

EXCLUDED = {
    "international_transport": "No fare source is connected, so travel to the country is not estimated. Only the cost of being there is.",
}


def _india_reference() -> dict[str, Any]:
    """Documented Indian costs to scale: per person per day, per room night, entry fees."""
    per_day: dict[str, dict[str, int]] = {}
    stays: dict[str, int] = {"low": 0, "high": 0, "n": 0}
    sightseeing: dict[str, int] = {"low": 0, "high": 0, "n": 0}
    used = []
    for destination in engine.destinations().values():
        if destination.missing:
            continue
        used.append(destination.name)
        for key, record in (
            ("food", destination.raw.get("food_per_person_day")),
            ("local_transport", destination.raw.get("local_transport_per_person_day")),
        ):
            if not record:
                continue
            bucket = per_day.setdefault(key, {"low": 0, "high": 0, "n": 0})
            bucket["low"] += record["low"]
            bucket["high"] += record["high"]
            bucket["n"] += 1
        room = destination.raw["stays"][0]["per_room_night"]
        stays["low"] += room["low"]
        stays["high"] += room["high"]
        stays["n"] += 1
        fees = destination.raw.get("sightseeing") or []
        if fees:
            sightseeing["low"] += sum(item["fee_per_person"]["low"] for item in fees)
            sightseeing["high"] += sum(item["fee_per_person"]["high"] for item in fees)
            sightseeing["n"] += 1
    for bucket in per_day.values():
        bucket["low"] = round(bucket["low"] / bucket["n"])
        bucket["high"] = round(bucket["high"] / bucket["n"])
    for bucket in (stays, sightseeing):
        if bucket["n"]:
            bucket["low"] = round(bucket["low"] / bucket["n"])
            bucket["high"] = round(bucket["high"] / bucket["n"])
    return {"categories": per_day, "stay_per_room_night": stays, "entry_fees_per_person": sightseeing, "from_destinations": used}


def _rupees(paise: int) -> str:
    return f"₹{paise / 100:,.0f}" if paise % 100 == 0 else f"₹{paise / 100:,.2f}"


def estimate(city_name: str, travellers: int = 2, days: int = 3) -> dict[str, Any]:
    city = catalog.get(city_name)
    if city is None:
        return {"status": "unknown_city", "message": f"{city_name} is not in the catalogue."}
    if city["evidence_tier"] != TIER:
        return {
            "status": "not_a_country_estimate",
            "message": (
                f"{city['name']} has its own cost record; price it with the India engine."
                if city["evidence_tier"] == 1
                else f"{city['name']} has no country price index, so only a connected provider can price it."
            ),
            "tier": city["evidence_tier"],
        }

    levels = catalog.price_levels()
    index = city["country_price_index"]
    india = _india_reference()
    nights = max(days - 1, 1)
    rooms = max(1, -(-travellers // 2))
    lines = []

    stay = india["stay_per_room_night"]
    if stay["n"]:
        lines.append({
            "category": "accommodation",
            "label": f"Room, {nights} nights, {rooms} room{'s' if rooms > 1 else ''}",
            "amount_low_paise": round(stay["low"] * index * rooms * nights),
            "amount_high_paise": round(stay["high"] * index * rooms * nights),
            "currency": "INR",
            "status": STATUS,
            "evidence_tier": TIER,
            "basis": (
                f"India's documented budget room of {_rupees(stay['low'])}-{_rupees(stay['high'])} per room per night "
                f"× {rooms} room{'s' if rooms > 1 else ''} × {nights} nights × the country index {index}× India."
            ),
        })

    for key, label in (("food", "Food"), ("local_transport", "Local transport")):
        record = india["categories"].get(key)
        if not record:
            continue
        lines.append({
            "category": key,
            "label": f"{label}, {days} days",
            "amount_low_paise": round(record["low"] * index * travellers * days),
            "amount_high_paise": round(record["high"] * index * travellers * days),
            "currency": "INR",
            "status": STATUS,
            "evidence_tier": TIER,
            "basis": (
                f"India's documented {label.lower()} of {_rupees(record['low'])}-{_rupees(record['high'])} per person per day "
                f"× {travellers} travellers × {days} days × the country index {index}× India."
            ),
        })

    fees = india["entry_fees_per_person"]
    if fees["n"] and fees["high"]:
        lines.append({
            "category": "sightseeing",
            "label": "Entry fees",
            "amount_low_paise": round(fees["low"] * index * travellers),
            "amount_high_paise": round(fees["high"] * index * travellers),
            "currency": "INR",
            "status": STATUS,
            "evidence_tier": TIER,
            "basis": (
                f"India's documented entry fees of {_rupees(fees['low'])}-{_rupees(fees['high'])} per person "
                f"× {travellers} travellers × the country index {index}× India."
            ),
        })

    return {
        "status": "ok",
        "tier": TIER,
        "tier_label": catalog.TIER_LABEL[TIER],
        "city": {"name": city["name"], "country": city["country"], "latitude": city["latitude"], "longitude": city["longitude"]},
        "country_index": index,
        "index_source": {
            "name": levels["source"]["name"],
            "indicators": levels["source"]["indicators"],
            "retrieved_at": levels["source"]["retrieved_at"],
            "method": levels["source"]["method"],
        },
        "india_reference": {
            "categories": india["categories"],
            "stay_per_room_night": india["stay_per_room_night"],
            "entry_fees_per_person": india["entry_fees_per_person"],
            "from_destinations": india["from_destinations"],
            "source": "The same dated records the India engine prices with.",
        },
        "travellers": travellers,
        "days": days,
        "nights": nights,
        "lines": lines,
        "excluded": EXCLUDED,
        "label": "Country-level estimate, not a city fare. Travel to the country is not included.",
    }
