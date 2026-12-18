"""Deterministic budget engine for StaySense.

Design rules, all enforced by tests:

* Money is integer paise. No floats anywhere in the arithmetic.
* Every figure carries an amount, a currency, a basis, a source and a status.
  Nothing is presented as a live fare or as available inventory.
* The four feasibility states come from the numbers, never from a wish to make a
  destination look affordable. If the cheapest documented plan does not fit, the
  answer is that it does not fit.
* No network, no clock, no randomness, no language model.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import hours as hours_provider
from . import verification as verification_provider
from ..providers import imagery as imagery_provider
from ..providers import provider_status

ENGINE_VERSION = "1.0.0"
DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "budget" / "india-trip-costs.json"
CONTINGENCY_PERCENT = 10
MAX_TRAVELLERS = 12
MAX_DAYS = 21
MAX_BUDGET_RUPEES = 10_000_000
SUPPORTED_CURRENCIES = ("INR",)

# Status vocabulary. A plan's line is only as strong as its weakest input.
STATUS_OFFICIAL = "official_published"
STATUS_THIRD_PARTY = "third_party_listed"
STATUS_INDICATIVE = "indicative"
STATUS_STRENGTH = {STATUS_OFFICIAL: 3, STATUS_THIRD_PARTY: 2, STATUS_INDICATIVE: 1}


class BudgetError(ValueError):
    """A request the engine refuses to answer, with a reason a caller can show."""


# --------------------------------------------------------------------------
# data loading
# --------------------------------------------------------------------------


@lru_cache(maxsize=1)
def load_costs(path: str | None = None) -> dict[str, Any]:
    data = json.loads(Path(path or DATA_PATH).read_text(encoding="utf-8"))
    for key in ("version", "currency", "origins", "destinations"):
        if key not in data:
            raise BudgetError(f"cost dataset is missing {key}")
    if data["currency"] not in SUPPORTED_CURRENCIES:
        raise BudgetError("cost dataset currency is not supported")
    for name, destination in data["destinations"].items():
        if not destination.get("transport"):
            raise BudgetError(f"{name} has no transport record")
        if not destination.get("stays"):
            raise BudgetError(f"{name} has no stay record")
    return data


def cost_sources() -> list[dict[str, Any]]:
    """Every source behind the dataset, once each, for the UI's provenance list."""
    seen: dict[str, dict[str, Any]] = {}
    for destination in load_costs()["destinations"].values():
        records = list(destination.get("transport", [])) + list(destination.get("stays", []))
        records += list(destination.get("sightseeing", []))
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            if destination.get(key):
                records.append(destination[key])
        for record in records:
            source = record.get("source") or {}
            url = source.get("url")
            if not url:
                continue
            seen[url] = {
                "publisher": source.get("publisher", ""),
                "url": url,
                "retrieved_at": source.get("retrieved_at", ""),
                "status": record.get("status", STATUS_INDICATIVE),
            }
    return sorted(seen.values(), key=lambda item: item["url"])


@dataclass(frozen=True)
class Destination:
    id: str
    name: str
    region: str
    country: str
    distance_km: int | None
    raw: dict[str, Any] = field(repr=False, compare=False)

    @property
    def missing(self) -> list[str]:
        gaps = []
        priced = [entry for entry in (self.raw.get("transport") or []) if entry.get("per_person_one_way")]
        if not priced:
            gaps.append("transport")
        if not self.raw.get("food_per_person_day"):
            gaps.append("food")
        if not self.raw.get("local_transport_per_person_day"):
            gaps.append("local_transport")
        if not self.raw.get("sightseeing"):
            gaps.append("sightseeing")
        return gaps


def destinations() -> dict[str, Destination]:
    found = {}
    for key, raw in load_costs()["destinations"].items():
        found[key] = Destination(
            id=key,
            name=raw["name"],
            region=raw.get("region", ""),
            country=raw.get("country", ""),
            distance_km=raw.get("distance_from_origin_km"),
            raw=raw,
        )
    return found


# --------------------------------------------------------------------------
# cost lines
# --------------------------------------------------------------------------


def _span(record: dict[str, Any], key: str) -> tuple[int, int]:
    span = record[key]
    low, high = int(span["low"]), int(span["high"])
    if low < 0 or high < low:
        raise BudgetError(f"{record.get('id', key)} has an invalid amount range")
    return low, high


def _weakest(*statuses: str) -> str:
    return min(statuses, key=lambda status: STATUS_STRENGTH.get(status, 0))


def cheapest_transport(destination: Destination) -> dict[str, Any]:
    return min(
        destination.raw["transport"],
        key=lambda option: (_span(option, "per_person_one_way")[0], option["duration_hours"]),
    )


def cheapest_stay(destination: Destination) -> dict[str, Any]:
    return min(destination.raw["stays"], key=lambda stay: _span(stay, "per_room_night")[0])


def _line(
    category: str,
    label: str,
    low: int,
    high: int,
    basis: str,
    status: str,
    source: dict[str, Any],
    currency: str,
    published: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        # The figures exactly as the page publishes them, so any number on screen
        # can be checked against the page it came from.
        "published": [
            {**item, "source_url": source.get("url", ""), "retrieved_at": source.get("retrieved_at", "")}
            for item in (published or [])
        ],
        "category": category,
        "label": label,
        "amount_low_paise": int(low),
        "amount_high_paise": int(high),
        "currency": currency,
        "basis": basis,
        "status": status,
        "source": {
            "publisher": source.get("publisher", ""),
            "url": source.get("url", ""),
            "retrieved_at": source.get("retrieved_at", ""),
        },
    }


def food_evidence(published_count: int) -> str:
    """How many separately published per-meal prices a food band rests on, said plainly."""
    if published_count >= 3:
        return f"This band rests on {published_count} separately published prices."
    if published_count == 1:
        return ("This band rests on 1 separately published price, which is one listing rather than a "
                "city's range: read it as a starting point.")
    return (f"This band rests on {published_count} separately published prices, which is fewer than three: "
            "read it as a starting point rather than a city's range.")


RANK = {"changed": 3, "withdrawn": 2, "unreadable": 2, "unpriced": 1, "not_checked": 1, "unchanged": 0}


def _line_verification(line: dict[str, Any]) -> dict[str, Any]:
    """Worst status among the figures this line actually cites, and only those figures."""
    figures = line.get("published") or []
    own = {item.get("text") for item in figures if item.get("text")}
    if not own:
        return {
            "status": "unpriced",
            "checked_at": verification_provider.load().get("checked_at"),
            "label": verification_provider.LABELS["unpriced"],
            "changed_figures": [],
        }
    line_url = (line.get("source") or {}).get("url")
    statuses: list[str] = []
    changed: list[str] = []
    for text in own:
        pages = {line_url}
        for item in figures:
            if item.get("text") == text and (item.get("source") or {}).get("url"):
                pages.add(item["source"]["url"])
        for url in pages:
            check = verification_provider.for_url(url)
            statuses.append(check["status"])
            if check["status"] == "changed" and text in check.get("changed_figures", []):
                changed.append(text)
    status = max(statuses, key=lambda value: RANK.get(value, 0)) if statuses else "not_checked"
    if status == "changed" and not changed:
        status = "unchanged"
    base = verification_provider.for_url(line_url)
    return {
        "status": status,
        "checked_at": base.get("checked_at"),
        "label": verification_provider.LABELS.get(status, status),
        "changed_figures": changed,
    }


def _sentence_join(*parts: str) -> str:
    out = ""
    for part in parts:
        part = (part or "").strip()
        if not part:
            continue
        if out and not out.endswith((".", "!", "?")):
            out += "."
        out = f"{out} {part}".strip()
    return out


def trip_lines(
    destination: Destination,
    travellers: int,
    days: int,
    nights: int,
    *,
    paid_sightseeing: bool = True,
    use_local_transport: bool = True,
) -> list[dict[str, Any]]:
    """The cost breakdown for one destination and party, at the cheapest documented options."""
    currency = load_costs()["currency"]
    rooms = math.ceil(travellers / 2)
    lines: list[dict[str, Any]] = []

    option = cheapest_transport(destination)
    per_person_low, per_person_high = _span(option, "per_person_one_way")
    lines.append(
        _line(
            "transport",
            f"{option['label']}, return",
            per_person_low * travellers * 2,
            per_person_high * travellers * 2,
            f"{option['basis']}. Return for {travellers} travellers: per-person one-way fare x 2 journeys.",
            option["status"],
            option["source"],
            currency,
            option.get("published"),
        )
    )

    stay = cheapest_stay(destination)
    room_low, room_high = _span(stay, "per_room_night")
    lines.append(
        _line(
            "accommodation",
            f"{stay['label']}, {nights} night{'s' if nights != 1 else ''}",
            room_low * rooms * nights,
            room_high * rooms * nights,
            f"{stay['basis']}. {rooms} room{'s' if rooms != 1 else ''} x {nights} night{'s' if nights != 1 else ''} for {travellers} travellers, two to a room.",
            stay["status"],
            stay["source"],
            currency,
            stay.get("published"),
        )
    )

    food = destination.raw.get("food_per_person_day")
    if food:
        food_low, food_high = _span(food, "low") if False else (int(food["low"]), int(food["high"]))
        lines.append(
            _line(
                "food",
                f"Food, {days} day{'s' if days != 1 else ''}",
                food_low * travellers * days,
                food_high * travellers * days,
                _sentence_join(food["basis"], food_evidence(len(food.get("published", []))),
                               f"{travellers} travellers x {days} days."),
                food["status"],
                food["source"],
                currency,
                food.get("published"),
            )
        )

    local = destination.raw.get("local_transport_per_person_day")
    if local and use_local_transport:
        local_low, local_high = int(local["low"]), int(local["high"])
        lines.append(
            _line(
                "local_transport",
                f"Local transport, {days} day{'s' if days != 1 else ''}",
                local_low * travellers * days,
                local_high * travellers * days,
                f"{local['basis']}. {travellers} travellers x {days} days.",
                local["status"],
                local["source"],
                currency,
                local.get("published"),
            )
        )

    if paid_sightseeing:
        for sight in destination.raw.get("sightseeing", []):
            fee_low, fee_high = _span(sight, "fee_per_person")
            entry = _line(
                "sightseeing",
                sight["label"],
                fee_low * travellers,
                fee_high * travellers,
                f"{sight['basis']}. {travellers} travellers.",
                sight["status"],
                sight["source"],
                currency,
                sight.get("published"),
            )
            entry["record_id"] = sight["id"]
            entry["image"] = imagery_provider.sightseeing_image(sight["id"])
            lines.append(entry)
    # Licensed photographs only. A stay card shows the area, never a property;
    # a food card carries no photograph at all and says why.
    for line in lines:
        # A line's status comes from its own figures: a page can change for another record's
        # figure without touching this one, and that must not flag this line.
        line["verification"] = _line_verification(line)
        if line["category"] == "accommodation":
            line["image"] = imagery_provider.stay_category_image(destination.id)
            line["area_image"] = imagery_provider.area_image(destination.id)
            line["image_note"] = (
                "Room photography and live availability for the listed property need an accommodation provider agreement."
            )
        if line["category"] == "food":
            line["image"] = imagery_provider.dish_image(destination.id)
            line["image_note"] = (
                "Restaurant names, menus and prices need a places provider key; the dish shown is the regional dish, not a plate from a listed restaurant."
            )
    return lines


def _map_stops(destination: Destination) -> dict[str, Any]:
    """Real coordinates from Wikidata, and the categories that have none yet."""
    stops = []
    centre = destination.raw.get("coords")
    if centre:
        stops.append({
            "id": f"area-{destination.id}",
            "kind": "area",
            "label": f"{destination.name} (area)",
            "lat": centre["lat"],
            "lon": centre["lon"],
            "source": centre["source"],
            "image": imagery_provider.destination_image(destination.id, role="area"),
        })
    for sight in destination.raw.get("sightseeing", []):
        coords = sight.get("coords")
        if not coords:
            continue
        stops.append({
            "id": sight["id"],
            "kind": "attraction",
            "label": sight["label"],
            "lat": coords["lat"],
            "lon": coords["lon"],
            "source": coords["source"],
            "image": imagery_provider.sightseeing_image(sight["id"]),
        })
    return {
        "center": {"lat": centre["lat"], "lon": centre["lon"]} if centre else None,
        "stops": stops,
        "categories": sorted({stop["kind"] for stop in stops}),
        "attribution": "OpenStreetMap contributors",
        "attribution_url": "https://www.openstreetmap.org/copyright",
        "tile_url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        "unavailable_categories": [
            {"kind": "stay", "reason": "No accommodation provider agreement, so no property pins."},
            {"kind": "food", "reason": "No places provider key, so no restaurant pins."},
        ],
    }


def _totals(lines: list[dict[str, Any]]) -> dict[str, int]:
    subtotal_low = sum(line["amount_low_paise"] for line in lines)
    subtotal_high = sum(line["amount_high_paise"] for line in lines)
    contingency_low = subtotal_low * CONTINGENCY_PERCENT // 100
    contingency_high = subtotal_high * CONTINGENCY_PERCENT // 100
    return {
        "subtotal_low_paise": subtotal_low,
        "subtotal_high_paise": subtotal_high,
        "contingency_low_paise": contingency_low,
        "contingency_high_paise": contingency_high,
        "floor_paise": subtotal_low + contingency_low,
        "expected_paise": subtotal_high + contingency_high,
    }


def classify(budget_paise: int, floor_paise: int, expected_paise: int, bare_paise: int) -> str:
    """One of within_budget, tight, over_budget, not_feasible. Order matters."""
    if budget_paise >= expected_paise:
        return "within_budget"
    if budget_paise >= floor_paise:
        return "tight"
    if budget_paise >= bare_paise:
        return "over_budget"
    return "not_feasible"


STATE_LABELS = {
    "within_budget": "Within budget",
    "tight": "Tight budget",
    "over_budget": "Over budget, possible with adjustments",
    "not_feasible": "Not feasible",
    "not_estimated": "Not estimated",
}


def _ceiling_divide(total: int, count: int) -> int:
    return -(-total // count)


# --------------------------------------------------------------------------
# the plan
# --------------------------------------------------------------------------


def _validate(request: dict[str, Any]) -> dict[str, Any]:
    costs = load_costs()
    origin = str(request.get("origin", "")).strip().lower()
    if origin not in costs["origins"]:
        raise BudgetError(f"origin must be one of: {', '.join(sorted(costs['origins']))}")

    currency = str(request.get("currency", costs["currency"])).upper()
    if currency not in SUPPORTED_CURRENCIES:
        raise BudgetError(f"only {', '.join(SUPPORTED_CURRENCIES)} is supported in this build")

    budget = request.get("budget") or {}
    try:
        amount = int(budget.get("amount", 0))
    except (TypeError, ValueError):
        raise BudgetError("budget amount must be a whole number of rupees") from None
    if amount <= 0 or amount > MAX_BUDGET_RUPEES:
        raise BudgetError(f"budget must be between 1 and {MAX_BUDGET_RUPEES} rupees")
    scope = str(budget.get("scope", "total"))
    if scope not in ("total", "per_person"):
        raise BudgetError("budget scope must be total or per_person")

    try:
        travellers = int(request.get("travellers", 1))
        days = int(request.get("days", 0))
    except (TypeError, ValueError):
        raise BudgetError("travellers and days must be whole numbers") from None
    if not 1 <= travellers <= MAX_TRAVELLERS:
        raise BudgetError(f"travellers must be between 1 and {MAX_TRAVELLERS}")
    if not 2 <= days <= MAX_DAYS:
        raise BudgetError(f"days must be between 2 and {MAX_DAYS}")

    destination = request.get("destination")
    if destination is not None:
        destination = str(destination).strip().lower()
        if destination not in costs["destinations"]:
            raise BudgetError(
                f"destination must be one of: {', '.join(sorted(costs['destinations']))}"
            )

    return {
        "origin": origin,
        "destination": destination,
        "amount_rupees": amount,
        "scope": scope,
        "travellers": travellers,
        "days": days,
        "nights": days - 1,
        "currency": currency,
    }


def _plan_for(
    destination: Destination,
    travellers: int,
    days: int,
    nights: int,
    budget_total_paise: int,
) -> dict[str, Any]:
    lines = trip_lines(destination, travellers, days, nights)
    totals = _totals(lines)
    # The bare plan is the smallest trip the dataset can price: the shortest
    # stay (2 days, 1 night), no paid sightseeing, everything else at its low end.
    bare_lines = trip_lines(destination, travellers, 2, 1, paid_sightseeing=False)
    bare = _totals(bare_lines)["floor_paise"]
    state = classify(budget_total_paise, totals["floor_paise"], totals["expected_paise"], bare)

    cheapest = cheapest_transport(destination)
    window_hours = (days - 1) * 24
    options = []
    for option in destination.raw["transport"]:
        low, high = _span(option, "per_person_one_way")
        round_trip = option["duration_hours"] * 2
        options.append(
            {
                "id": option["id"],
                "mode": option["mode"],
                "label": option["label"],
                "legs": option["legs"],
                "duration_hours": option["duration_hours"],
                "round_trip_hours": round_trip,
                "per_person_one_way_low_paise": low,
                "per_person_one_way_high_paise": high,
                "published": option.get("published", []),
                "return_total_low_paise": low * travellers * 2,
                "return_total_high_paise": high * travellers * 2,
                "fits_trip_window": round_trip <= window_hours,
                "basis": option["basis"],
                "status": option["status"],
                "source": option["source"],
                "image": imagery_provider.mode_image(option["mode"]),
            }
        )
    fastest = min(options, key=lambda item: item["duration_hours"])

    return {
        "destination": {
            "id": destination.id,
            "name": destination.name,
            "region": destination.region,
            "country": destination.country,
            "distance_from_origin_km": destination.distance_km,
            "coords": destination.raw.get("coords"),
            "image": imagery_provider.destination_image(destination.id),
        },
        "map": _map_stops(destination),
        "travellers": travellers,
        "days": days,
        "nights": nights,
        "rooms": math.ceil(travellers / 2),
        "lines": lines,
        "contingency_percent": CONTINGENCY_PERCENT,
        "totals": totals,
        "per_person": {
            "floor_paise": _ceiling_divide(totals["floor_paise"], travellers),
            "expected_paise": _ceiling_divide(totals["expected_paise"], travellers),
        },
        "budget": {
            "scope": None,
            "total_paise": budget_total_paise,
            "remaining_paise": budget_total_paise - totals["expected_paise"],
            "deficit_vs_floor_paise": max(0, totals["floor_paise"] - budget_total_paise),
            "deficit_vs_expected_paise": max(0, totals["expected_paise"] - budget_total_paise),
        },
        "feasibility": {
            "state": state,
            "label": STATE_LABELS[state],
        },
        "cheapest_plan": {
            "bare_paise": bare,
            "bare_nights": 1,
            "description": "Cheapest documented combination: one night, the cheapest room and transport, food and local transport at the low end, no paid sightseeing.",
        },
        "transport": {
            "cheapest_option_id": cheapest["id"],
            "fastest_option_id": fastest["id"],
            "options": options,
            "trip_window_hours": window_hours,
            "any_option_fits_window": any(item["fits_trip_window"] for item in options),
        },
        "duration": {
            "trip_window_hours": window_hours,
            "cheapest_round_trip_hours": cheapest["duration_hours"] * 2,
            "fastest_round_trip_hours": fastest["duration_hours"] * 2,
            "cheapest_fits_window": cheapest["duration_hours"] * 2 <= window_hours,
        },
    }


def _adjustments(plan: dict[str, Any], budget_total_paise: int) -> list[dict[str, Any]]:
    """Documented levers that lower the bill, with the saving each one carries."""
    totals = plan["totals"]
    deficit = max(0, totals["floor_paise"] - budget_total_paise)
    ideas: list[dict[str, Any]] = []
    if deficit == 0:
        return ideas

    for nights in range(plan["nights"] - 1, 0, -1):
        shorter = _totals(trip_lines(destinations()[plan["destination"]["id"]], plan["travellers"], nights + 1, nights))
        saving = totals["floor_paise"] - shorter["floor_paise"]
        if saving <= 0:
            continue
        ideas.append(
            {
                "action": f"Shorten to {nights + 1} days and {nights} night{'s' if nights != 1 else ''}",
                "saves_paise": saving,
                "covers_deficit": saving >= deficit,
                "note": "Fewer nights cut the room and the daily food and local transport lines.",
            }
        )
        break

    paid = [line for line in plan["lines"] if line["category"] == "sightseeing" and line["amount_low_paise"] > 0]
    if paid:
        saving = sum(line["amount_low_paise"] for line in paid)
        ideas.append(
            {
                "action": "Skip the paid sightseeing tickets",
                "saves_paise": saving,
                "covers_deficit": saving >= deficit,
                "note": "Free temples, viewpoints and markets stay in the plan.",
            }
        )
    return ideas



def starting_price(destination: Destination, travellers: int = 2, days: int = 3) -> dict[str, Any]:
    """The cheapest documented plan for a short trip, so a card can say "from"."""
    if destination.missing:
        return {"priced": False, "reason": f"no {', '.join(destination.missing)} record in the dataset"}
    lines = trip_lines(destination, travellers, days, days - 1)
    totals = _totals(lines)
    return {
        "priced": True,
        "travellers": travellers,
        "days": days,
        "floor_paise": totals["floor_paise"],
        "expected_paise": totals["expected_paise"],
        "per_person_floor_paise": totals["floor_paise"] // travellers,
        "basis": f"Cheapest documented plan for {travellers} travellers over {days} days, contingency included.",
    }


def _sections(
    destination: Destination,
    travellers: int,
    days: int,
    nights: int,
    plan: dict[str, Any],
) -> dict[str, Any]:
    """The material each tab of the trip dashboard shows. No new arithmetic
    beyond multiplying a published per-unit figure by the party, and every
    figure keeps the page it came from."""
    rooms = plan["rooms"]
    raw = destination.raw

    stays = []
    for stay in raw["stays"]:
        low, high = _span(stay, "per_room_night")
        stays.append(
            {
                "id": stay["id"],
                "label": stay["label"],
                "per_room_night_low_paise": low,
                "per_room_night_high_paise": high,
                "total_low_paise": low * rooms * nights,
                "total_high_paise": high * rooms * nights,
                "rooms": rooms,
                "nights": nights,
                "basis": stay["basis"],
                "status": stay["status"],
                "source": stay["source"],
                "published": stay.get("published", []),
                "image": imagery_provider.stay_category_image(destination.id),
            }
        )

    food_raw = raw["food_per_person_day"]
    priced_items = len(food_raw.get("published", []))
    food_low, food_high = int(food_raw["low"]), int(food_raw["high"])
    local_raw = raw.get("local_transport_per_person_day")
    local_low, local_high = ((int(local_raw["low"]), int(local_raw["high"])) if local_raw else (0, 0))
    food = {
        "per_person_day_low_paise": food_low,
        "per_person_day_high_paise": food_high,
        "total_low_paise": food_low * travellers * days,
        "total_high_paise": food_high * travellers * days,
        "priced_items": priced_items,
        "basis": _sentence_join(food_raw["basis"], food_evidence(priced_items)),
        "status": food_raw["status"],
        "source": food_raw["source"],
        "published": food_raw.get("published", []),
        "image": imagery_provider.dish_image(destination.id),
        "local_transport": (
            {
                "per_person_day_low_paise": local_low,
                "per_person_day_high_paise": local_high,
                "basis": local_raw["basis"],
                "source": local_raw["source"],
                "published": local_raw.get("published", []),
            }
            if local_raw
            else None
        ),
    }

    attractions = []
    for sight in raw["sightseeing"]:
        listed_hours = hours_provider.hours_line(destination.id, sight["id"])
        fee_low = sight["fee_per_person"]["low"]
        fee_high = sight["fee_per_person"]["high"]
        attractions.append(
            {
                "id": sight["id"],
                "label": sight["label"],
                "free": fee_low == 0 and fee_high == 0,
                "fee_per_person_low_paise": fee_low,
                "fee_per_person_high_paise": fee_high,
                "total_low_paise": fee_low * travellers,
                "total_high_paise": fee_high * travellers,
                "basis": sight["basis"],
                "status": sight["status"],
                "source": sight["source"],
                "published": sight.get("published", []),
                "coords": sight.get("coords"),
                "image": imagery_provider.sightseeing_image(sight["id"]),
                "hours": listed_hours["hours"],
                "hours_status": listed_hours["hours_status"],
                "hours_note": listed_hours["hours_note"],
                "hours_source": listed_hours["hours_source"],
            }
        )

    return {
        "stays": {
            "options": stays,
            "provider": provider_status()["stays"],
            "note": (
                "One published budget band, not a property. Live rates, room photographs and "
                "availability need an accommodation provider agreement; until then this is the "
                "documented band for the category."
            ),
        },
        "food": food,
        "attractions": {
            "items": attractions,
            "note": (
                "Entry costs are as published. Opening hours, tickets and restaurant menus need a "
                "places provider key; the dish photograph shows the regional dish, not a plate "
                "from a listed restaurant."
            ),
        },
        "itinerary": _itinerary(destination, travellers, days, nights, plan, attractions),
    }


def _day_costs(
    plan: dict[str, Any],
    days: int,
    nights: int,
    travellers: int,
    placement: dict[str, int],
) -> list[dict[str, Any]]:
    """Split the cost lines across the days so the days add up to the plan total.

    The allocation rule is arithmetic on the published lines, not a new estimate:
    the return fare is one documented one-way fare per traveller on the first and the
    last day, a night's room band sits on the day it is slept, and food, local travel
    and a sight's entry fee sit on the day they are used. Contingency is 10 per cent
    of the trip subtotal, split per day and trued up on the last day, so the days sum
    to exactly the floor and the expected total the plan states.
    """
    rows: list[dict[str, Any]] = [{"day": day, "items": [], "subtotal_low_paise": 0, "subtotal_high_paise": 0}
                                  for day in range(1, days + 1)]

    def add(day: int, label: str, category: str, low: int, high: int) -> None:
        row = rows[day - 1]
        row["items"].append({"label": label, "category": category, "low_paise": low, "high_paise": high})
        row["subtotal_low_paise"] += low
        row["subtotal_high_paise"] += high

    cheapest = next(
        (option for option in plan["transport"]["options"] if option["id"] == plan["transport"]["cheapest_option_id"]),
        plan["transport"]["options"][0],
    )
    one_way_low = cheapest["per_person_one_way_low_paise"] * travellers
    one_way_high = cheapest["per_person_one_way_high_paise"] * travellers
    add(1, f"Outbound: {cheapest['label']}", "transport", one_way_low, one_way_high)
    if days > 1:
        add(days, f"Return: {cheapest['label']}", "transport", one_way_low, one_way_high)
    else:
        add(1, f"Return: {cheapest['label']}", "transport", one_way_low, one_way_high)

    for line in plan["lines"]:
        category = line["category"]
        if category == "accommodation":
            per_night_low = line["amount_low_paise"] // max(1, nights)
            per_night_high = line["amount_high_paise"] // max(1, nights)
            for night in range(1, min(nights, days) + 1):
                add(night, f"Night {night} room band", "accommodation", per_night_low, per_night_high)
            leftover_nights = max(0, nights - days)
            if leftover_nights:
                add(days, f"{leftover_nights} further night{'s' if leftover_nights != 1 else ''}", "accommodation",
                    per_night_low * leftover_nights, per_night_high * leftover_nights)
        elif category in ("food", "local_transport"):
            per_day_low = line["amount_low_paise"] // days
            per_day_high = line["amount_high_paise"] // days
            label = "Food for the day" if category == "food" else "Local transport for the day"
            for day in range(1, days + 1):
                add(day, label, category, per_day_low, per_day_high)
        elif category == "sightseeing":
            day = placement.get(line.get("record_id"), days)
            add(day, line["label"], category, line["amount_low_paise"], line["amount_high_paise"])

    contingency_low = plan["totals"]["contingency_low_paise"]
    contingency_high = plan["totals"]["contingency_high_paise"]
    allocated_low = allocated_high = 0
    for row in rows[:-1]:
        row["contingency_low_paise"] = row["subtotal_low_paise"] * plan["contingency_percent"] // 100
        row["contingency_high_paise"] = row["subtotal_high_paise"] * plan["contingency_percent"] // 100
        allocated_low += row["contingency_low_paise"]
        allocated_high += row["contingency_high_paise"]
    rows[-1]["contingency_low_paise"] = contingency_low - allocated_low
    rows[-1]["contingency_high_paise"] = contingency_high - allocated_high
    for row in rows:
        row["total_low_paise"] = row["subtotal_low_paise"] + row["contingency_low_paise"]
        row["total_high_paise"] = row["subtotal_high_paise"] + row["contingency_high_paise"]
    return rows


def _itinerary(
    destination: Destination,
    travellers: int,
    days: int,
    nights: int,
    plan: dict[str, Any],
    attractions: list[dict[str, Any]],
) -> dict[str, Any]:
    """A shape for the days built only from what the dataset holds: the journey,
    the nights, the sights with their listed hours, and what each day costs.
    No clock times are invented and nothing is booked."""
    options = plan["transport"]["options"]
    cheapest = next(
        (option for option in options if option["id"] == plan["transport"]["cheapest_option_id"]),
        options[0],
    )
    others = [
        {
            "label": option["label"],
            "duration_hours": option["duration_hours"],
            "per_person_one_way_low_paise": option["per_person_one_way_low_paise"],
            "per_person_one_way_high_paise": option["per_person_one_way_high_paise"],
            "basis": option["basis"],
            "source": option["source"],
        }
        for option in options
        if option["id"] != cheapest["id"]
    ]
    travel_days = {1, days} if days > 1 else {1}
    free_days = [day for day in range(1, days + 1) if day not in travel_days]
    queue = [item for item in attractions if item["free"]] + [item for item in attractions if not item["free"]]
    placement: dict[str, int] = {}
    placed: list[tuple[int, dict[str, Any]]] = []
    for day in free_days:
        if not queue:
            break
        sight = queue.pop(0)
        placement[sight["id"]] = day
        placed.append((day, sight))

    def sight_item(sight: dict[str, Any]) -> dict[str, Any]:
        return {
            "kind": "sight",
            "title": sight["label"],
            "detail": sight["basis"],
            "hours": sight.get("hours"),
            "hours_status": sight.get("hours_status"),
            "hours_note": sight.get("hours_note"),
            "hours_source": sight.get("hours_source"),
        }

    out_days = []
    for day in range(1, days + 1):
        items = []
        travels = day in travel_days
        if day == 1:
            items.append(
                {
                    "kind": "travel",
                    "title": cheapest["label"],
                    "detail": f"{cheapest['duration_hours']} hours each way by the cheapest documented route. "
                    + " ".join(cheapest["legs"]),
                    "alternatives": others,
                    "alternatives_note": (
                        "Other documented services on this pair, with their own published fares."
                        if others
                        else "This is the only service the dataset documents for this pair. "
                        "Other departures were not read, so the plan does not offer them."
                    ),
                }
            )
            items.append(
                {
                    "kind": "stay",
                    "title": f"Check in for {nights} night{'s' if nights != 1 else ''}",
                    "detail": "Room band as published for the category.",
                }
            )
        if day == days:
            items.append(
                {
                    "kind": "travel",
                    "title": "Return journey",
                    "detail": f"{cheapest['duration_hours']} hours back by the same documented route.",
                }
            )
        for placed_day, sight in placed:
            if placed_day == day:
                items.append(sight_item(sight))
        entry: dict[str, Any] = {
            "day": day,
            "kind": "travel" if travels else "in_city",
            "travel_hours": cheapest["duration_hours"] if travels else 0,
            "items": items,
        }
        if travels:
            entry["travel_note"] = (
                f"This day carries a documented journey of {cheapest['duration_hours']} hours, so no "
                "sightseeing stop is scheduled on it. The sights sit on the days without a journey."
                if free_days
                else f"This day carries a documented journey of {cheapest['duration_hours']} hours, and the "
                f"trip has no day without a journey, so no sightseeing fits at this length."
            )
        out_days.append(entry)

    not_fitting = [sight_item(sight) for sight in queue]
    for item in not_fitting:
        item["reason"] = (
            f"A {days}-day trip on a {cheapest['duration_hours']}-hour journey leaves "
            f"{len(free_days)} day{'s' if len(free_days) != 1 else ''} without travel, and "
            f"{len(placed) + len(not_fitting)} sight{'s' if len(placed) + len(not_fitting) != 1 else ''} "
            "to see, so this one does not fit."
        )
    not_fitting_note = None
    extra_day = None
    if not_fitting:
        if days < MAX_DAYS:
            longer = _totals(trip_lines(destination, travellers, days + 1, days))
            extra_day = {
                "days": days + 1,
                "floor_paise": longer["floor_paise"],
                "expected_paise": longer["expected_paise"],
                "added_floor_paise": longer["floor_paise"] - plan["totals"]["floor_paise"],
                "added_expected_paise": longer["expected_paise"] - plan["totals"]["expected_paise"],
            }
        parts = [
            "One more day would give another day without a journey, at the documented room, food and "
            "local travel rates." if extra_day
            else "This is the longest trip the engine prices, so no longer plan is offered."
        ]
        if others:
            shortest = min(others, key=lambda option: option["duration_hours"])
            parts.append(
                f"The other documented service on this pair is {shortest['label']} at "
                f"{shortest['duration_hours']} hours each way."
            )
        not_fitting_note = " ".join(parts)

    costs = _day_costs(plan, days, nights, travellers, placement)
    for entry, row in zip(out_days, costs):
        entry["cost"] = row
    return {
        "days": out_days,
        "not_fitting": not_fitting,
        "not_fitting_note": not_fitting_note,
        "extra_day": extra_day,
        "note": (
            "A suggested shape for the days, built from the journey, the nights and the sights in the "
            "dataset. A day that carries a documented journey is not given a sightseeing stop. No times or "
            "bookings are claimed; where a source publishes opening hours they are shown, and where it does "
            "not the plan says so."
        ),
        "cost_note": (
            "Each day carries the share of the documented costs it uses: one one-way fare per traveller "
            "on the first and last day, a night's room band on the day it is slept, food and local travel "
            "per day, and a sight's entry fee on the day it is listed. Contingency is 10 per cent of the "
            "trip subtotal, split across the days and trued up on the last one, so the days add up to the "
            "same floor and expected total as the breakdown above."
        ),
    }


def plan_trip(request: dict[str, Any]) -> dict[str, Any]:
    """Answer one budget question. Pure function of the request and the dataset."""
    clean = _validate(request)
    travellers = clean["travellers"]
    days = clean["days"]
    nights = clean["nights"]
    budget_total = clean["amount_rupees"] * 100
    if clean["scope"] == "per_person":
        budget_total *= travellers

    found = destinations()
    result: dict[str, Any] = {
        "status": "ok",
        "engine_version": ENGINE_VERSION,
        "currency": clean["currency"],
        "request": {
            "origin": clean["origin"],
            "destination": clean["destination"],
            "budget": {
                "amount_rupees": clean["amount_rupees"],
                "scope": clean["scope"],
                "total_paise": budget_total,
            },
            "travellers": travellers,
            "days": days,
            "nights": nights,
        },
        "sources": cost_sources(),
        "providers": provider_status(),
        "data_notes": [
            "No live fare, seat or room availability is used. Every figure is a dated public listing or a published tariff, marked with its status.",
            "Contingency is 10 per cent of the subtotal and is included in both the floor and the expected total.",
        ],
    }

    if clean["destination"]:
        destination = found[clean["destination"]]
        if destination.missing:
            result["status"] = "incomplete_data"
            result["plan"] = None
            result["feasibility"] = {"state": "not_estimated", "label": STATE_LABELS["not_estimated"]}
            result["missing_data"] = destination.missing
            unpublished = destination.raw.get("not_published") or {}
            detail = f" {unpublished['reason']}" if unpublished.get("section") in destination.missing and unpublished.get("reason") else ""
            result["message"] = (
                f"{destination.name} cannot be priced yet: the dataset has no {', '.join(destination.missing)} record. "
                "Nothing is estimated in its place." + detail
            )
            result["alternatives"] = _alternatives(found, clean, budget_total, exclude=destination.id)
            return result

        plan = _plan_for(destination, travellers, days, nights, budget_total)
        plan["budget"]["scope"] = clean["scope"]
        plan["sections"] = _sections(destination, travellers, days, nights, plan)
        result["plan"] = plan
        result["feasibility"] = plan["feasibility"]
        # Only the pages this plan actually used, so the provenance list matches
        # the numbers on screen.
        used = {}
        for line in plan["lines"]:
            url = line["source"]["url"]
            if url:
                used[url] = {
                    "publisher": line["source"]["publisher"],
                    "url": url,
                    "retrieved_at": line["source"]["retrieved_at"],
                    "status": line["status"],
                }
        result["sources"] = sorted(used.values(), key=lambda item: item["url"])
        result["images"], result["licences"] = _image_provenance(plan)
        result["adjustments"] = _adjustments(plan, budget_total)
        result["alternatives"] = _alternatives(found, clean, budget_total, exclude=destination.id)
        return result

    result["plan"] = None
    result["feasibility"] = {"state": "not_estimated", "label": STATE_LABELS["not_estimated"]}
    result["alternatives"] = _alternatives(found, clean, budget_total, exclude=None)
    result["message"] = "No destination was named, so this is the list of destinations ranked for the budget given."
    return result


def _image_provenance(plan: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    """Every image the response carries, with the credit that must be shown with it."""
    seen: dict[str, dict] = {}
    candidates = [plan["destination"].get("image")]
    candidates += [line.get("image") for line in plan["lines"]]
    candidates += [line.get("area_image") for line in plan["lines"]]
    candidates += [option.get("image") for option in plan["transport"]["options"]]
    candidates += [stop.get("image") for stop in plan.get("map", {}).get("stops", [])]
    for image in candidates:
        if image and image.get("credit"):
            seen[image["key"]] = {"key": image["key"], "role": image["role"],
                                  "subject": image["subject"], **image["credit"]}
    images = sorted(seen.values(), key=lambda item: item["key"])
    return images, images


def _alternatives(
    found: dict[str, Destination],
    clean: dict[str, Any],
    budget_total: int,
    exclude: str | None,
) -> list[dict[str, Any]]:
    rows = []
    for key, destination in found.items():
        if key == exclude or destination.missing:
            continue
        plan = _plan_for(destination, clean["travellers"], clean["days"], clean["nights"], budget_total)
        fits_nights = 0
        for nights in range(1, 15):
            candidate = _totals(trip_lines(destination, clean["travellers"], nights + 1, nights))
            if candidate["floor_paise"] <= budget_total:
                fits_nights = nights
        rows.append(
            {
                "id": key,
                "name": destination.name,
                "region": destination.region,
                "floor_paise": plan["totals"]["floor_paise"],
                "expected_paise": plan["totals"]["expected_paise"],
                "state": plan["feasibility"]["state"],
                "label": plan["feasibility"]["label"],
                "shortfall_paise": max(0, plan["totals"]["floor_paise"] - budget_total),
                "max_nights_that_fit": fits_nights,
                "cheapest_transport": plan["transport"]["cheapest_option_id"],
                "travel_hours": plan["duration"]["cheapest_round_trip_hours"],
                "coords": destination.raw.get("coords"),
                "image": imagery_provider.destination_image(destination.id, role="card"),
            }
        )
    order = {"within_budget": 0, "tight": 1, "over_budget": 2, "not_feasible": 3}
    rows.sort(key=lambda row: (order[row["state"]], row["floor_paise"]))
    return rows


def plan_alternatives(request: dict[str, Any]) -> dict[str, Any]:
    """Destinations ranked for a budget, with no destination named."""
    return plan_trip({**request, "destination": None})
