"""The worldwide destination catalogue, and which evidence tier each place has.

Three tiers, and the product must never blur them:

1. **Tier 1, city sources.** A destination with its own dated cost record (today:
   four Indian destinations). Everything in a plan is a published figure.
2. **Tier 2, country estimate.** A city with no cost record of its own whose
   country has a published price index (World Bank PPP conversion factor over the
   official exchange rate, indexed to India). Any figure built from it is a
   country-level estimate and is labelled as one, never as a city fare.
3. **Tier 3, provider.** Nothing published. A connected provider would supply
   live prices; until then the place is searchable and says what is missing.

The catalogue itself is GeoNames cities15000: names, countries, coordinates and
populations exactly as published, under CC BY 4.0.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from . import engine

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "budget"
CITIES_PATH = DATA_DIR / "world-cities.json"
PRICES_PATH = DATA_DIR / "country-price-levels.json"

TIER_ONE = 1
TIER_TWO = 2
TIER_THREE = 3

TIER_LABEL = {
    TIER_ONE: "City sources",
    TIER_TWO: "Country estimate",
    TIER_THREE: "Provider needed",
}


@lru_cache(maxsize=1)
def catalogue() -> dict:
    data = json.loads(CITIES_PATH.read_text(encoding="utf-8"))
    if not data.get("source", {}).get("licence"):
        raise ValueError("the city catalogue must carry its source and licence")
    return data


@lru_cache(maxsize=1)
def price_levels() -> dict:
    data = json.loads(PRICES_PATH.read_text(encoding="utf-8"))
    if not data.get("source", {}).get("method"):
        raise ValueError("country price levels must carry their method and source")
    return data


@lru_cache(maxsize=1)
def priced_cities() -> dict:
    """Destination names that have their own dated cost record, by lowercase name."""
    return {destination.name.lower(): destination for destination in engine.destinations().values()}


def tier_for(city: dict) -> int:
    name = city["name"].lower()
    if city.get("priced_destination") or (city.get("country") == "IN" and name in priced_cities()):
        return TIER_ONE
    if city.get("iso3") and city["iso3"] in price_levels()["countries"]:
        return TIER_TWO
    return TIER_THREE


def _with_tier(city: dict) -> dict:
    record = {
        "id": city["id"],
        "name": city["name"],
        "country": city.get("country_name") or city.get("country"),
        "country_code": city.get("country"),
        "latitude": city["lat"],
        "longitude": city["lon"],
        "population": city["population"],
    }
    tier = tier_for(city)
    record["evidence_tier"] = tier
    record["evidence_label"] = TIER_LABEL[tier]
    if tier == TIER_ONE:
        destination = city.get("priced_destination") or priced_cities()[city["name"].lower()]
        record["evidence_note"] = (
            f"Dated cost record for {destination.name}, a named place with its own record, not a GeoNames city."
            if city.get("named_place") else f"Dated cost record for {destination.name}."
        )
        record["catalogue_row"] = "named place" if city.get("named_place") else "GeoNames city"
        record["destination_id"] = destination.id
        record["starting_price"] = engine.starting_price(destination)
    elif tier == TIER_TWO and city.get("country") == "IN":
        # A country index for India is 1.0× India: it says nothing about a city
        # inside that country, so this place is named as unpriced instead.
        record["evidence_label"] = "Not priced yet"
        record["evidence_note"] = (
            "No city cost record. A country index cannot stand in for a city inside the same country, "
            "so this place is not priced rather than estimated."
        )
        record["priced"] = False
    elif tier == TIER_TWO:
        level = price_levels()["countries"][city["iso3"]]
        record["evidence_note"] = (
            f"No city cost record. Country-level price index {level['index_vs_india']}× India "
            f"({level['country']}, World Bank, {max(level['ppp_year'], level['fx_year'])}). An estimate, not a city fare."
        )
        record["country_price_index"] = level["index_vs_india"]
    else:
        record["evidence_note"] = "No city cost record and no country price index. A connected provider would supply live prices."
    return record


@lru_cache(maxsize=1)
def _indexed() -> list[dict]:
    """Every city, with its country's ISO-3 code, plus every destination that has
    its own cost record even when it is too small for the world catalogue."""
    indexed = [dict(city) for city in catalogue()["cities"]]
    seen = {city["name"].lower() for city in indexed}
    for destination in priced_cities().values():
        if destination.name.lower() in seen:
            # A name is not an identity: GeoNames carries a Kōchi in Japan as well as Kochi in
            # India. Only a city in the record's own country may inherit its prices.
            for city in indexed:
                if city["name"].lower() == destination.name.lower() and city.get("country") == "IN":
                    city["priced_destination"] = destination
            continue
        coordinates = destination.raw.get("coords") or {}
        indexed.append({
            "id": f"priced-{destination.id}",
            "name": destination.name,
            "ascii": destination.name,
            "country": "IN",
            "country_name": destination.country or "India",
            "iso3": "IND",
            "lat": coordinates.get("lat"),
            "lon": coordinates.get("lon"),
            "population": 0,
            "timezone": "Asia/Kolkata",
            "priced_destination": destination,
            "named_place": True,
        })
    return indexed


def _score(text: str, city: dict) -> int:
    """How well a place answers the query: whole name, then a word in it, then a
    fragment, then the country. A fragment match is what puts Yenagoa ahead of
    the place a traveller meant when they typed Goa, so it ranks last."""
    names = [city["name"].lower(), (city.get("ascii") or "").lower()]
    for name in names:
        if not name:
            continue
        if name == text:
            return 4
        if name.startswith(text):
            return 3
        words = name.replace("-", " ").split()
        if any(word.startswith(text) for word in words):
            return 3
        # A fragment is not a match: "goa" inside "Yenagoa" is a different place.
    country = (city.get("country_name") or "").lower()
    return 0 if text in country else -1


def search(query: str, limit: int = 20) -> list[dict]:
    """Search by city name, then by country name. Whole names and words in a name
    come before fragments, and bigger places win ties."""
    text = (query or "").strip().lower()
    if not text:
        return []
    scored = []
    for city in _indexed():
        score = _score(text, city)
        if score >= 0:
            scored.append((score, city))
    scored.sort(key=lambda pair: (-pair[0], -pair[1]["population"]))
    return [_with_tier(city) for _, city in scored[:limit]]


def get(name: str) -> dict | None:
    text = (name or "").strip().lower()
    matches = [city for city in _indexed() if city["name"].lower() == text]
    if not matches:
        return None
    matches.sort(key=lambda city: -city["population"])
    return _with_tier(matches[0])


def coverage(non_indian_sample: int = 20) -> dict:
    """How much of the world the product can say something honest about."""
    cities = _indexed()
    tiers = {TIER_ONE: 0, TIER_TWO: 0, TIER_THREE: 0}
    for city in cities:
        tiers[tier_for(city)] += 1
    non_indian = [city for city in cities if city.get("country") != "IN"]
    non_indian.sort(key=lambda city: -city["population"])
    sample = []
    for city in non_indian[:non_indian_sample]:
        record = _with_tier(city)
        sample.append({
            "name": record["name"],
            "country": record["country"],
            "tier": record["evidence_tier"],
            "tier_label": record["evidence_label"],
        })
    sample_tiers = {TIER_ONE: 0, TIER_TWO: 0, TIER_THREE: 0}
    for item in sample:
        sample_tiers[item["tier"]] += 1
    return {
        "searchable_destinations": len(cities),
        "tier_one_cities": tiers[TIER_ONE],
        "tier_two_cities": tiers[TIER_TWO],
        "tier_three_cities": tiers[TIER_THREE],
        "countries_with_a_price_index": len(price_levels()["countries"]),
        "catalogue_source": catalogue()["source"],
        "price_index_source": price_levels()["source"],
        "non_indian_sample": sample,
        "non_indian_sample_tiers": sample_tiers,
    }


FEATURED = (
    "Manali", "Mysuru", "Hampi", "Madikeri (Coorg)",
    "Kathmandu", "Lisbon", "Tokyo", "Bangkok", "Istanbul", "Hanoi",
)


def featured(limit: int = 10) -> list[dict]:
    """A fixed, named list of places, each resolved through the catalogue.

    Nothing is invented: a name the catalogue does not hold is left out, and each
    card carries the tier and the note that goes with it.
    """
    cards = []
    for name in FEATURED:
        city = get(name)
        if city is None:
            continue
        cards.append(city)
        if len(cards) >= limit:
            break
    return cards
