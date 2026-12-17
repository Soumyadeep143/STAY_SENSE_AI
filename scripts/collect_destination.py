"""Build a candidate cost record for a city from the pages it can be read from.

The refusal is the default. A city only becomes a candidate record when every line the
engine needs - transport from the origin, a stay band, a food band, local transport and at
least one priced sight - is read from a page, with the URL, the read date and the verbatim
published figure attached to it. Anything else is written as a refusal that names the
missing line, and nothing is estimated to fill the gap.

Sources, and why these:
  Wikivoyage raw wikitext   one page per city, listings carry price and hours fields.
  The origin's fare table   erail.in renders train lists but not fares in its HTML, so the
                            adapter reports itself unavailable instead of guessing a fare.

Usage:
  python3 scripts/collect_destination.py --city Mangalore [--city Udupi ...]
  python3 scripts/collect_destination.py --city Ooty --origin bengaluru
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "backend/data/budget/candidates"
UA = "StaySense/1.0 (destination collector; contact: staysense)"
WIKIVOYAGE = "https://en.wikivoyage.org/w/index.php"
TODAY = date.today().isoformat()
COLLECTOR_VERSION = "1.0.0"

REQUIRED = ("transport", "stays", "food", "local_transport", "sightseeing")
MONEY = re.compile(r"(?:₹|Rs\.?)\s?([0-9][0-9,]*)(?:\s?[-–—to]{1,3}\s?(?:₹|Rs\.?)?\s?([0-9][0-9,]*))?", re.I)
LISTING_FIELDS = ("name|alt|type|url|email|address|lat|long|directions|phone|tollfree|fax|hours|price|"
                  "wikidata|lastedit|content|checkin|checkout|wikipedia")


def rupees(text: str) -> int:
    return int(text.replace(",", ""))


def fetch(page: str) -> tuple[str, str]:
    """The page's raw wikitext, following a redirect once, and the URL it came from."""
    url = f"{WIKIVOYAGE}?title={urllib.parse.quote(page)}&action=raw"
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=30) as response:
        text = response.read().decode("utf-8")
    redirect = re.match(r"#REDIRECT\s*\[\[([^\]|#]+)", text.strip(), re.I)
    if redirect:
        return fetch(redirect.group(1).strip())
    return text, f"https://en.wikivoyage.org/wiki/{urllib.parse.quote(page.replace(' ', '_'))}"


def sections(text: str) -> dict[str, str]:
    """Top-level sections only: a subsection's text belongs to its parent section."""
    out: dict[str, str] = {}
    current = "lead"
    buffer: list[str] = []
    for line in text.splitlines():
        heading = re.match(r"^==(?!=)\s*(.+?)\s*(?<!=)==\s*$", line)
        if heading:
            out[current] = "\n".join(buffer)
            current = heading.group(1).strip().lower()
            buffer = []
        else:
            buffer.append(line)
    out[current] = "\n".join(buffer)
    return out


def listings(block: str, kinds: tuple[str, ...] = ("see", "do", "eat", "sleep", "listing", "buy", "drink")) -> list[dict[str, str]]:
    out = []
    pattern = r"\{\{\s*(?:" + "|".join(kinds) + r")\s*\|"
    for chunk in re.split(pattern, block)[1:]:
        chunk = chunk.split("}}")[0]
        fields: dict[str, str] = {}
        for part in re.split(r"\|\s*(?=(?:" + LISTING_FIELDS + r")\s*=)", chunk):
            key, sep, value = part.partition("=")
            key = key.strip().lower()
            if sep and key in LISTING_FIELDS.split("|") and key not in fields:
                fields[key] = value.strip()
        if fields.get("name"):
            out.append(fields)
    return out


def prices(text: str) -> list[tuple[int, int]]:
    found = []
    for match in MONEY.finditer(text or ""):
        low = rupees(match.group(1))
        high = rupees(match.group(2)) if match.group(2) else low
        if low > 0:
            found.append((min(low, high), max(low, high)))
    return found


def money(low: int, high: int) -> str:
    return f"₹{low:,}" if low == high else f"₹{low:,}-₹{high:,}"


def source(url: str) -> dict[str, str]:
    return {"publisher": "Wikivoyage", "url": url, "retrieved_at": TODAY}


def sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text or "")) if part.strip()]


def transport_line(block: str, origin: str, url: str) -> tuple[dict | None, str]:
    """A journey from the origin with a published fare, quoted, or the reason there is none."""
    origin_words = {origin.lower(), "bangalore" if origin.lower() == "bengaluru" else origin.lower()}
    candidates = []
    for sentence in sentences(block):
        low = sentence.lower()
        if not any(word in low for word in origin_words):
            continue
        found = prices(sentence)
        if not found:
            continue
        hours = re.search(r"([0-9]{1,2}(?:\.[0-9])?)\s*(?:hours|hrs|h)\b", low)
        candidates.append((sentence, found[0], int(float(hours.group(1))) if hours else None))
    if not candidates:
        return None, (
            f"no published fare from {origin.title()} appears in the page's Get in section, and the "
            "fare-table adapter is unavailable, so transport is not priced"
        )
    sentence, (low, high), hours = candidates[0]
    if hours is None:
        return None, (
            "the page publishes a fare from the origin but no journey duration, so a travel day "
            "cannot be described without inventing a duration"
        )
    return {
        "id": "collected-train",
        "mode": "train" if "train" in sentence.lower() else ("bus" if "bus" in sentence.lower() else "road"),
        "label": f"{origin.title()} to the city, as the page describes it",
        "per_person_one_way": {"low": low * 100, "high": high * 100},
        "duration_hours": hours,
        "legs": [sentence],
        "basis": sentence,
        "status": "third_party_listed",
        "source": source(url),
        "published": [{"label": "Journey fare from the origin, as published", "text": sentence}],
    }, ""


def stay_line(block: str, url: str) -> tuple[dict | None, str]:
    found = []
    for listing in listings(block, ("sleep", "listing")):
        if listing.get("type") and listing["type"].lower() != "sleep":
            continue
        for low, high in prices(listing.get("price", "")):
            found.append((low, high, listing["name"], listing.get("price", "")))
    if not found:
        return None, "the page carries no sleep listing with a published room price"
    found.sort()
    low, high, name, verbatim = found[0]
    median = int(statistics.median([value for pair in found for value in pair[:2]]))
    return {
        "id": "collected-stay",
        "label": f"Budget room band from {len(found)} priced sleep listings",
        "per_room_night": {"low": low * 100, "high": max(high, median) * 100},
        "basis": (
            f"The cheapest published room price on the page is {money(low, high)} at {name}; the band runs "
            f"from that listing to the median of the {len(found)} priced listings."
        ),
        "status": "third_party_listed",
        "source": source(url),
        "published": [{"label": name, "text": verbatim}],
    }, ""


def food_line(block: str, url: str) -> tuple[dict | None, str]:
    found = []
    for listing in listings(block, ("eat", "listing", "drink")):
        if listing.get("type") and listing["type"].lower() not in ("eat", "drink"):
            continue
        for low, high in prices(listing.get("price", "")):
            found.append((low, high, listing["name"], listing.get("price", "")))
    if len(found) < 2:
        return None, f"the page carries {len(found)} priced eat listing(s); a daily band needs at least two"
    found.sort()
    cheapest = found[0][0]
    median = int(statistics.median([pair[0] for pair in found]))
    return {
        "low": cheapest * 2 * 100,
        "high": max(median, cheapest) * 2 * 100,
        "basis": (
            f"Two budget meals a day from the {len(found)} priced eat listings on the page: the cheapest is "
            f"{money(found[0][0], found[0][1])} at {found[0][2]}, the median {money(median, median)}."
        ),
        "status": "third_party_listed",
        "source": source(url),
        "published": [{"label": found[0][2], "text": found[0][3]}],
    }, ""


def local_line(block: str, url: str) -> tuple[dict | None, str]:
    found = []
    for sentence in sentences(block):
        for low, high in prices(sentence):
            found.append((low, high, sentence))
    if not found:
        return None, "the page's Get around section publishes no local fare"
    found.sort()
    low, high, sentence = found[0]
    return {
        "low": low * 100,
        "high": max(high, low * 2) * 100,
        "basis": f"Two local trips a day at the fare the page publishes: {sentence}",
        "status": "third_party_listed",
        "source": source(url),
        "published": [{"label": "Local fare, as published", "text": sentence}],
    }, ""


def sightseeing_lines(blocks: list[str], url: str) -> tuple[list[dict], str]:
    out = []
    for block in blocks:
        for listing in listings(block, ("see", "do")):
            found = prices(listing.get("price", ""))
            if not found:
                continue
            low, high = found[0]
            entry = {
                "id": re.sub(r"[^a-z0-9]+", "-", listing["name"].lower()).strip("-")[:40],
                "label": listing["name"],
                "fee_per_person": {"low": low * 100, "high": high * 100},
                "basis": f"{listing['name']} entry as the page publishes it: {listing.get('price', '')}",
                "status": "third_party_listed",
                "source": source(url),
                "published": [{"label": listing["name"], "text": listing.get("price", "")}],
            }
            if listing.get("hours"):
                entry["hours_listed"] = listing["hours"]
            out.append(entry)
    if not out:
        return [], "the page carries no see or do listing with a published entry fee"
    return out, ""


def collect(city: str, origin: str) -> dict:
    try:
        text, url = fetch(city)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
        return {"city": city, "status": "refused", "reason": f"the page could not be read ({error})",
                "missing": list(REQUIRED), "collector": COLLECTOR_VERSION}
    parts = sections(text)
    get_in = parts.get("get in", "") + "\n" + parts.get("by train", "") + "\n" + parts.get("by bus", "")
    get_around = parts.get("get around", "")
    gates: dict[str, dict] = {}
    missing: list[str] = []

    transport, why = transport_line(get_in, origin, url)
    gates["transport"] = {"ok": bool(transport), "reason": why, "line": transport}
    if not transport:
        missing.append(f"transport: {why}")

    stay, why = stay_line(parts.get("sleep", ""), url)
    gates["stays"] = {"ok": bool(stay), "reason": why, "line": stay}
    if not stay:
        missing.append(f"stays: {why}")

    food, why = food_line(parts.get("eat", "") + "\n" + parts.get("drink", ""), url)
    gates["food"] = {"ok": bool(food), "reason": why, "line": food}
    if not food:
        missing.append(f"food: {why}")

    local, why = local_line(get_around, url)
    gates["local_transport"] = {"ok": bool(local), "reason": why, "line": local}
    if not local:
        missing.append(f"local_transport: {why}")

    sights, why = sightseeing_lines([parts.get("see", ""), parts.get("do", "")], url)
    gates["sightseeing"] = {"ok": bool(sights), "reason": why, "count": len(sights), "lines": sights}
    if not sights:
        missing.append(f"sightseeing: {why}")

    record = {
        "id": re.sub(r"[^a-z0-9]+", "-", city.lower()).strip("-"),
        "name": city,
        "country": "India",
        "collector": {
            "version": COLLECTOR_VERSION,
            "collected_at": TODAY,
            "origin": origin,
            "page": url,
            "gates": {key: {k: v for k, v in gate.items() if k not in ("line", "lines")} for key, gate in gates.items()},
        },
        "status": "candidate" if not missing else "refused",
        "missing": missing,
    }
    if not missing:
        record["record"] = {
            "name": city,
            "region": "",
            "country": "India",
            "transport": [transport],
            "stays": [stay],
            "food_per_person_day": food,
            "local_transport_per_person_day": local,
            "sightseeing": sights,
        }
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", action="append", required=True)
    parser.add_argument("--origin", default="bengaluru")
    parser.add_argument("--write", action="store_true", help="write the candidate or refusal to backend/data/budget/candidates")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    refused = 0
    for city in args.city:
        record = collect(city, args.origin)
        if args.write:
            path = OUT_DIR / f"{record['id']}.json"
            path.write_text(json.dumps(record, indent=2) + "\n")
        print(f"\n{city}: {record['status'].upper()}")
        for key, gate in record["collector"]["gates"].items():
            mark = "ok  " if gate["ok"] else "MISS"
            print(f"  {mark} {key:16} {gate.get('reason') or ''}{'' if gate['ok'] else ''}")
        for item in record["missing"]:
            print(f"  - {item}")
        if record["status"] == "refused":
            refused += 1
    return 1 if refused else 0


if __name__ == "__main__":
    sys.exit(main())
