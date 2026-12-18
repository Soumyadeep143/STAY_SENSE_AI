"""Accept a new figure for a cited record, as a separate, confirmed act.

A re-read never edits a record. This script shows what the page says now beside what the
record holds, with both read dates, and only writes when --confirm is passed. Every
accepted change is appended to backend/data/budget/verification-accepted.json with the
old figure, the new one, both dates and the page, so a change to a price is as traceable
as the price itself.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COSTS = ROOT / "backend/data/budget/india-trip-costs.json"
AUDIT = ROOT / "backend/data/budget/verification-accepted.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect_destination import http  # same reader the collector uses


def figures_on_page(url: str, wanted: list[str]) -> list[dict]:
    """What the page says now for the figures the record holds."""
    try:
        html = http(url)
    except Exception as error:
        return [{"quote": quote, "found": None, "error": str(error)} for quote in wanted]
    flat = re.sub(r"<[^>]+>", " ", html).replace(",", "")
    out = []
    for quote in wanted:
        digits = [token.replace(",", "") for token in re.findall(r"[0-9][0-9,]*", quote)]
        found = [token for token in digits
                 if re.search(r"(?<![0-9])" + re.escape(token) + r"(?![0-9])", flat)]
        out.append({"quote": quote, "found": found, "missing": [token for token in digits if token not in flat]})
    return out


def show(destination: str, category: str, url: str | None = None) -> dict | None:
    costs = json.loads(COSTS.read_text())
    record = costs["destinations"].get(destination)
    if not record:
        print(f"no such destination: {destination}")
        return None
    entries = record.get(category) if isinstance(record.get(category), list) else [record.get(category)]
    entries = [entry for entry in entries if entry]
    if not entries:
        print(f"{destination} has no {category} line")
        return None
    entry = entries[0]
    page = url or (entry.get("source") or {}).get("url")
    quotes = [item.get("text", "") for item in entry.get("published", []) if item.get("text")]
    print(f"{destination} · {category}")
    print(f"  record read {entry.get('source', {}).get('retrieved_at')} from {page}")
    for quote in quotes:
        print(f"  record holds: {quote}")
    print(f"  page says now ({date.today().isoformat()}):")
    for result in figures_on_page(page, quotes):
        if result.get("error"):
            print(f"    {result['quote']}: page unreadable ({result['error']})")
        elif result["missing"]:
            print(f"    {result['quote']}: NOT FOUND on the page now (missing {result['missing']})")
        else:
            print(f"    {result['quote']}: still on the page")
    return {"destination": destination, "category": category, "page": page, "quotes": quotes}


def accept(payload: dict, new_text: str, quote: str, note: str) -> None:
    costs = json.loads(COSTS.read_text())
    record = costs["destinations"][payload["destination"]]
    entry = record[payload["category"]][0] if isinstance(record.get(payload["category"]), list) else record[payload["category"]]
    for item in entry.get("published", []):
        if item.get("text") == quote:
            item["text"] = new_text
            item["accepted_from"] = quote
            item["accepted_at"] = date.today().isoformat()
            break
    else:
        print("that figure is not on the record; nothing written")
        return
    entry["source"]["retrieved_at"] = date.today().isoformat()
    COSTS.write_text(json.dumps(costs, indent=2) + "\n")
    audit = json.loads(AUDIT.read_text()) if AUDIT.exists() else {"changes": []}
    audit["changes"].append({
        "at": date.today().isoformat(),
        "destination": payload["destination"],
        "category": payload["category"],
        "page": payload["page"],
        "old": quote,
        "new": new_text,
        "note": note,
    })
    AUDIT.write_text(json.dumps(audit, indent=2) + "\n")
    print(f"accepted: {quote} -> {new_text}. Record read date set to {date.today().isoformat()}.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", required=True)
    parser.add_argument("--category", default="transport")
    parser.add_argument("--url")
    parser.add_argument("--accept", help="the new figure text, exactly as the page publishes it")
    parser.add_argument("--replaces", help="the recorded figure text this replaces")
    parser.add_argument("--note", default="")
    parser.add_argument("--confirm", action="store_true", help="write the change; without it nothing is written")
    args = parser.parse_args()
    payload = show(args.destination, args.category, args.url)
    if not payload:
        return 1
    if args.accept:
        if not args.confirm:
            print("\nnothing written: pass --confirm to accept this change")
            return 0
        if not args.replaces:
            print("\nnothing written: --replaces must name the figure being replaced")
            return 1
        accept(payload, args.accept, args.replaces, args.note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
