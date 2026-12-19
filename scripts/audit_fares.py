"""Sweep every fare the records use through the distance gate, and show the numbers.

For each figure whose source is a per-train fare page, this prints the distance that page
reports, the leg's documented distance (the median of what the pair's own page lists) and the
ratio between them, so it is visible whether a fare sits inside the gate or near its edge.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import collect_destination as collector

COSTS = ROOT / "backend/data/budget/india-trip-costs.json"
AUDIT = ROOT / "backend/data/budget/verification-accepted.json"


def fares_in_records() -> list[dict]:
    costs = json.loads(COSTS.read_text())
    out = []
    for destination_id, record in costs["destinations"].items():
        for entry in record.get("transport", []) or []:
            for item in entry.get("published", []) or []:
                url = (item.get("source") or {}).get("url") or ""
                if "train-fare" not in url:
                    continue
                out.append({"destination": destination_id, "figure": item.get("text"), "url": url,
                            "in_record": True})
    return out


def fares_in_audit() -> list[dict]:
    if not AUDIT.exists():
        return []
    out = []
    for change in json.loads(AUDIT.read_text()).get("changes", []):
        if "train-fare" in (change.get("page") or ""):
            out.append({"destination": change["destination"], "figure": change.get("new"), "url": change["page"],
                        "in_record": False})
    return out


def leg_distance(from_code: str, to_code: str) -> int | None:
    documented = collector.pair_km(from_code, to_code)
    return int(statistics.median(documented.values())) if documented else None


def main() -> int:
    rows = []
    seen = set()
    for item in fares_in_records() + fares_in_audit():
        match = re.search(r"train-fare/([0-9]{4,5})\?from=([A-Z]+)&to=([A-Z]+)", item["url"])
        if not match:
            continue
        key = (match.group(1), match.group(2), match.group(3), item["destination"])
        if key in seen:
            continue
        seen.add(key)
        train, from_code, to_code = match.groups()
        fare, why = collector.train_fare(train, from_code, to_code)
        page_km = fare["km"] if fare else None
        leg_km = leg_distance(from_code, to_code)
        ratio = (page_km / leg_km) if page_km and leg_km else None
        inside = ratio is not None and ratio <= collector.DISTANCE_GATE
        rows.append({
            "destination": item["destination"], "train": train, "pair": f"{from_code}-{to_code}",
            "figure": item["figure"], "page_km": page_km, "leg_km": leg_km,
            "ratio": round(ratio, 2) if ratio else None, "inside_gate": inside,
            "in_record": item["in_record"], "why": why,
        })
    print(f"{'destination':11} {'train':6} {'pair':10} {'page km':>7} {'leg km':>7} {'ratio':>6}  gate   figure")
    for row in rows:
        print(f"{row['destination']:11} {row['train']:6} {row['pair']:10} {str(row['page_km']):>7} "
              f"{str(row['leg_km']):>7} {str(row['ratio']):>6}  {'inside' if row['inside_gate'] else 'OUTSIDE':7} {row['figure']}")
    outside = [row for row in rows if not row["inside_gate"]]
    print(f"\n{len(rows)} fares checked, {len(outside)} outside the gate (threshold {collector.DISTANCE_GATE}x)")
    for row in outside:
        print(f"  OUTSIDE: {row['destination']} {row['train']} {row['pair']} ratio {row['ratio']} {row['why']}")
    return 1 if outside else 0


if __name__ == "__main__":
    sys.exit(main())
