"""Run the collector across a list of cities, with every gate and the distance gate in force.

Nothing is published from here: each city is written to backend/data/budget/candidates as a
candidate (all five gates pass), a partial (some pass, and the record names what is missing
and what would price it), or a refusal (nothing usable was read).
"""
from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import collect_destination as collector

OUT = ROOT / "backend/data/budget/candidates"
SUMMARY = OUT / "_summary.json"

NEXT_STEPS = {
    "transport": "a readable published fare for the leg from Bengaluru, from a fare table or the train's own fare page",
    "stays": "a page that publishes room rates for at least two properties",
    "food": "three separately published per-meal prices, from the city page or a restaurant's own menu",
    "local_transport": "a published local fare, such as an auto or bus rate on the city page",
    "sightseeing": "a published entry fee for at least one sight",
}

CANDIDATES = [
    ("Mangalore", "MAQ", "Mangalore"),
    ("Udupi", "UD", "Udupi"),
    ("Kochi", "ERS", "Kochi"),
    ("Hassan", "HAS", "Hassan"),
    ("Hubballi", "UBL", "Hubli"),
    ("Belagavi", "BGM", "Belgaum"),
    ("Tirupati", "TPTY", "Tirupati"),
    ("Vijayawada", "BZA", "Vijayawada"),
    ("Visakhapatnam", "VSKP", "Visakhapatnam"),
    ("Bhubaneswar", "BBS", "Bhubaneswar"),
    ("Puri", "PURI", "Puri"),
    ("Kolkata", "HWH", "Kolkata"),
    ("Patna", "PNBE", "Patna"),
    ("Lucknow", "LKO", "Lucknow"),
    ("Agra", "AGC", "Agra"),
    ("Gwalior", "GWL", "Gwalior"),
    ("Bhopal", "BPL", "Bhopal"),
    ("Nagpur", "NGP", "Nagpur"),
    ("Pune", "PUNE", "Pune"),
    ("Ahmedabad", "ADI", "Ahmedabad"),
    ("Jodhpur", "JU", "Jodhpur"),
    ("Dehradun", "DDN", "Dehradun"),
    ("Haridwar", "HW", "Haridwar"),
    ("Coimbatore", "CBE", "Coimbatore"),
    ("Madurai", "MDU", "Madurai"),
]


def station_name(code: str) -> str:
    try:
        html = collector.http(f"https://erail.in/station-live/{code}")
    except Exception:
        return ""
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    return title.group(1).strip() if title else ""


# A city's station is often not named after the city: Kochi's is Ernakulam, Kolkata's is Howrah.
STATION_ALIASES = {"Kochi": ("Ernakulam",), "Kolkata": ("Howrah",), "Mangalore": ("Mangalore", "Mangaluru")}


def station_matches(city: str, code: str) -> tuple[bool, str]:
    name = station_name(code)
    wanted = STATION_ALIASES.get(city, (city,))
    lowered = name.lower()
    return (any(word.lower()[:5] in lowered for word in wanted), name)


def trains_for(station: str, limit: int = 8) -> list[str]:
    documented = collector.pair_km("SBC", station)
    return list(documented)[:limit]


def run(city: str, code: str, page: str) -> dict:
    ok, name = station_matches(city, code)
    if not ok:
        return {"id": collector.re.sub(r"[^a-z0-9]+", "-", city.lower()).strip("-"), "name": city,
                "status": "refused", "missing": [f"station: code {code} resolves to '{name}', not {city}"],
                "collector": {"version": collector.COLLECTOR_VERSION, "station": code, "checked_at": date.today().isoformat()}}
    record = collector.collect(city, "bengaluru", station=code, trains=trains_for(code), follow=True)
    gates = record["collector"]["gates"]
    passed = [key for key, gate in gates.items() if gate.get("ok")]
    missing = record.get("missing", [])
    if not missing:
        record["status"] = "candidate"
    elif passed:
        record["status"] = "partial"
        record["missing_parts"] = [item.split(":")[0] for item in missing]
        record["next_steps"] = {part: NEXT_STEPS.get(part, "") for part in record["missing_parts"]}
    else:
        record["status"] = "refused"
    record["collector"]["station_name"] = name
    record["collector"]["gates_passed"] = passed
    return record


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        records = list(pool.map(lambda item: run(*item), CANDIDATES))
    counts: dict[str, int] = {}
    gate_refusals = 0
    for record in records:
        counts[record["status"]] = counts.get(record["status"], 0) + 1
        for line in record.get("missing", []):
            if line.startswith("transport") and "whole route" in line:
                gate_refusals += 1
        (OUT / f"{record['id']}.json").write_text(json.dumps(record, indent=2) + "\n")
    summary = {"checked_at": date.today().isoformat(), "counts": counts,
               "gate_refusals": gate_refusals, "cities": len(records)}
    SUMMARY.write_text(json.dumps(summary, indent=2) + "\n")
    for record in sorted(records, key=lambda item: item["status"]):
        passed = record.get("collector", {}).get("gates_passed", [])
        print(f"{record['status']:9} {record['name']:14} passed={len(passed)}/5 "
              f"missing={record.get('missing_parts', [])}")
    print(f"\n{len(records)} cities: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items()))
          + f"; fares refused by the distance gate: {gate_refusals}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
