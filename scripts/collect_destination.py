"""Build a candidate cost record for a city from the pages it can be read from.

The refusal is the default. A city only becomes a candidate record when every line the
engine needs - transport from the origin, a stay band, a food band (three per-meal prices,
not one), local transport and at least one priced sight - is read from a page, with the URL, the read date and the verbatim
published figure attached to it. Anything else is written as a refusal that names the
missing line, and nothing is estimated to fill the gap.

Sources, and why these:
  Wikivoyage raw wikitext   one page per city, listings carry price and hours fields.
  erail.in per-train fare page   the pair list does not carry fares, but each train's own
                            fare page does, per segment: sleeper and 3AC, the distance and the
                            running time, all on one page with its own URL.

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
COLLECTOR_VERSION = "1.1.0"
ORIGIN_CODES = {"bengaluru": "SBC", "bengaluru city": "SBC"}

REQUIRED = ("transport", "stays", "food", "local_transport", "sightseeing")
MONEY = re.compile(r"(?:₹|Rs\.?)\s?([0-9][0-9,]*)(?:\s?[-–—to]{1,3}\s?(?:₹|Rs\.?)?\s?([0-9][0-9,]*))?", re.I)
LISTING_FIELDS = ("name|alt|type|url|email|address|lat|long|directions|phone|tollfree|fax|hours|price|"
                  "wikidata|lastedit|content|checkin|checkout|wikipedia")


ERAIL = "https://erail.in"
BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def http(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "ignore")


def pair_trains(from_code: str, to_code: str) -> tuple[list[dict], str]:
    """The trains erail lists between two station codes, with their documented distance."""
    url = f"{ERAIL}/trains-between-stations/{from_code}/{to_code}"
    html = http(url)
    trains = []
    for chunk in re.split(r"(?=<tr)", html):
        number = re.search(r"train=([0-9]{4,5})", chunk)
        km = re.search(r"([0-9]{2,4})\s*km", chunk)
        hours = re.search(r"([0-9]{1,2}:[0-9]{2})\s*hr", chunk)
        if number and km and hours:
            trains.append({"train": number.group(1), "km": int(km.group(1)), "time": hours.group(1)})
    return trains, url


DISTANCE_GATE = 1.35  # a fare page may report up to 35% more distance than the leg and still be the segment


def pair_km(from_code: str, to_code: str) -> dict[str, int]:
    """The distance each train on a pair is documented as running between those two stations."""
    try:
        html = http(f"{ERAIL}/trains-between-stations/{from_code}/{to_code}")
    except Exception:
        return {}
    found: dict[str, int] = {}
    for chunk in re.split(r"(?=data-train=)", html):
        train = re.search(r"data-train='([0-9]{4,5})_", chunk)
        km = re.search(r"([0-9]{2,4})\s*km", chunk)
        if train and km:
            found.setdefault(train.group(1), int(km.group(1)))
    return found


def distance_gate(page_km: int | None, leg_km: int | None) -> tuple[bool, str]:
    """A fare page that reports far more distance than the leg is quoting the whole route.

    The gate is hard: a fare that fails it is refused, because a warning nobody reads is the
    same failure as no check once the collector runs unattended.
    """
    if page_km is None or leg_km is None:
        return False, "no documented distance for this leg, so the fare cannot be tied to the segment"
    ratio = page_km / leg_km if leg_km else 0
    if ratio > DISTANCE_GATE:
        return False, (
            f"the page reports {page_km} km for this train but the leg is {leg_km} km ({ratio:.1f}x), "
            "so it is quoting the train's whole route rather than this segment"
        )
    return True, ""


def train_fare(train: str, from_code: str, to_code: str, expect_km: int | None = None) -> tuple[dict | None, str]:
    """The published fare table for one train over one segment, read from its own page."""
    url = f"{ERAIL}/train-fare/{train}?from={from_code}&to={to_code}"
    try:
        html = http(url)
    except Exception as error:
        return None, f"the fare page for train {train} could not be read ({error})"
    table = html.find("Individual passenger fare")
    if table < 0:
        return None, f"train {train}'s page carries no fare table"
    table_html = html[table:]
    header = re.search(r"<tr>(.*?)</tr>", table_html, re.S)
    names = re.findall(r"<th>\s*([0-9A-Z]{2})\s*</th>", header.group(1)) if header else []
    row = re.search(r"<td>\s*Adult\s*</td>(.*?)</tr>", table_html, re.S)
    if not row:
        return None, f"train {train}'s fare table has no adult row"
    cells = re.findall(r"<td>\s*(?:<b>)?\s*([0-9,]+|-)\s*(?:</b>)?\s*</td>", row.group(1))
    if not names or len(cells) != len(names):
        return None, f"train {train}'s fare table headers and adult row do not line up"
    # Columns are whatever the page's own header says: a train without 1A does not shift the rest.
    classes = dict(zip(names, cells))
    if classes.get("SL") in (None, "-") or classes.get("3A") in (None, "-"):
        return None, f"train {train} publishes no sleeper and 3AC fare for this segment"
    km = re.search(r"([0-9,]+)\s*km", html)
    hours = re.search(r"([0-9]{1,2}:[0-9]{2})\s*hr", html)
    page_km = int(km.group(1).replace(",", "")) if km else None
    if expect_km is not None:
        ok, why = distance_gate(page_km, expect_km)
        if not ok:
            return None, f"train {train}: {why}"
    return {
        "train": train,
        "url": url,
        "km": page_km,
        "time": hours.group(1) if hours else None,
        "sl": rupees(classes["SL"]),
        "three_a": rupees(classes["3A"]),
        "classes": {key: value for key, value in classes.items() if value != "-"},
    }, ""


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


def transport_line(trains: list[str], station: str, origin_code: str, origin: str, city: str) -> tuple[dict | None, str]:
    """The documented train fare for this pair, read from each train's own fare page.

    The fare, the distance and the running time all come off that one page. The cheapest
    sleeper fare becomes the low end of the band and the 3AC fare the high end, exactly as
    the hand-built records do. If no listed train publishes both, the line is refused.
    """
    if not trains:
        return None, (
            "no train number was supplied for this pair, and the collector will not invent one: "
            "the fare is read per train from its own fare page"
        )
    fares = []
    reasons = []
    # The leg's documented distance is what the pair's own page says, taken as the median of the
    # trains it lists, so a fare page can be checked against the segment rather than trusted.
    documented = pair_km(origin_code, station)
    leg_km = int(statistics.median(documented.values())) if documented else None
    if leg_km is None:
        return None, f"no documented distance for this leg ({origin_code} to {station}), so no fare can be tied to it"
    for train in trains:
        number = train.strip()
        fare, why = train_fare(number, origin_code, station, expect_km=leg_km)
        if fare:
            fares.append(fare)
        else:
            reasons.append(why)
    if not fares:
        return None, "; ".join(reasons) or "no listed train publishes a sleeper and 3AC fare for this segment"
    best = min(fares, key=lambda item: item["sl"])
    hours = None
    if best["time"]:
        whole, _, minutes = best["time"].partition(":")
        hours = int(whole) + (1 if int(minutes or 0) >= 30 else 0)
    if hours is None:
        return None, f"train {best['train']}'s fare page publishes no running time, so a travel day cannot be described"
    basis = (
        f"Published fare table for train {best['train']} over {best['km']} km: sleeper Rs {best['sl']} and "
        f"3AC Rs {best['three_a']} per adult, one way. Read from the train's own fare page."
    )
    return {
        "id": f"collected-train-{best['train']}",
        "mode": "train",
        "label": f"Train {best['train']}, {origin.title()} to {city}",
        "per_person_one_way": {"low": best["sl"] * 100, "high": best["three_a"] * 100},
        "duration_hours": hours,
        "legs": [f"{origin.title()} to {city} by train {best['train']}, about {hours} hours"],
        "distance_km": best["km"],
        "basis": basis,
        "status": "third_party_listed",
        "source": {"publisher": "erail.in, IRCTC fare table", "url": best["url"], "retrieved_at": TODAY},
        "published": [
            {"label": "Sleeper (SL), per adult, one way", "text": f"Rs {best['sl']}"},
            {"label": "3AC (3A), per adult, one way", "text": f"Rs {best['three_a']}"},
        ],
        "other_trains_read": [
            {"train": fare["train"], "url": fare["url"], "sl": fare["sl"], "three_a": fare["three_a"]}
            for fare in fares if fare["train"] != best["train"]
        ],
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


def meal_prices(listing: dict) -> list[tuple[int, int]]:
    """Only a per-meal price counts: a room rate or a group platter is not a meal price."""
    text = listing.get("price", "")
    if re.search(r"per\s+(room|night|person\s+for\s+two)|for\s+two|double\s+room", text, re.I):
        return []
    return [(low, high) for low, high in prices(text) if low <= 1000]


SKIP_MENU_HOSTS = ("facebook.com", "fb.com", "instagram.com", "twitter.com", "x.com",
                   "tripadvisor.", "zomato.", "swiggy.", "yelp.", "google.")


def menu_prices(listing: dict) -> tuple[list[tuple[int, int, str, str]], dict | None]:
    """Prices off a restaurant's own published menu page, each quoted with its item text."""
    url = (listing.get("url") or "").strip()
    if not url.startswith("http") or any(host in url.lower() for host in SKIP_MENU_HOSTS):
        return [], None
    try:
        html = http(url)
    except Exception:
        return [], None
    text = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-z]+;", " ", text)
    text = " ".join(text.split())
    out = []
    for match in re.finditer(r"([A-Za-z][A-Za-z ()&'.-]{2,40}?)\s*(?:Rs\.?|₹)\s?([0-9][0-9,]{1,4})", text):
        low = rupees(match.group(2))
        if 20 <= low <= 1000:
            out.append((low, low, match.group(1).strip(), match.group(0).strip()))
        if len(out) >= 6:
            break
    if not out:
        return [], None
    host = urllib.parse.urlparse(url).netloc.replace("www.", "")
    return out, {"publisher": host, "url": url, "retrieved_at": TODAY}


MEAL_WORDS = re.compile(r"\b(meal|thali|breakfast|lunch|dinner|snack|plate|per person|a day)\b", re.I)


def prose_meals(block: str) -> list[tuple[int, int, str, str]]:
    """A per-meal price the page states in prose, quoted as the sentence it appears in."""
    out = []
    for sentence in sentences(block):
        if not MEAL_WORDS.search(sentence):
            continue
        for low, high in prices(sentence):
            if low <= 1000:
                out.append((low, high, "A meal as the page describes it", sentence))
    return out


def evidence_sentence(count: int) -> str:
    """The count of separately published prices, in the same sentence as the arithmetic."""
    if count >= 3:
        return f"This band rests on {count} separately published prices."
    if count == 1:
        return ("This band rests on 1 separately published price, which is one listing rather than a "
                "city's range: read it as a starting point.")
    return (f"This band rests on {count} separately published prices, which is fewer than three: read it "
            "as a starting point rather than a city's range.")


def food_line(block: str, url: str, listings_extra: list[dict] | None = None) -> tuple[dict | None, str]:
    found = []
    sources: list[dict] = []
    for listing in listings(block, ("eat", "drink")):
        for low, high in meal_prices(listing):
            found.append((low, high, listing["name"], listing.get("price", "")))
        from_menu, menu_source = menu_prices(listing)
        for low, high, item, quote in from_menu:
            found.append((low, high, item, quote))
        if from_menu and menu_source and menu_source not in sources:
            sources.append(menu_source)
    prose_block = re.sub(r"\{\{(?:eat|drink|listing)\s*\|.*?\}\}", " ", block, flags=re.S)
    for entry in prose_meals(prose_block):
        found.append(entry)
    if len(found) < 3:
        return None, (
            f"the page carries {len(found)} separately published per-meal price(s); a daily band needs "
            "at least three, because one or two prices is one restaurant, not a city"
        )
    found.sort()
    cheapest = found[0][0]
    median = int(statistics.median([pair[0] for pair in found]))
    page_source = source(url)
    all_sources = [page_source] + [entry for entry in sources if entry["url"] != url]
    return {
        "low": cheapest * 2 * 100,
        "high": max(median, cheapest) * 2 * 100,
        "priced_items": len(found),
        "sources": all_sources,
        "basis": (
            f"Two budget meals a day from the {len(found)} separately published per-meal prices: the "
            f"cheapest is {money(found[0][0], found[0][1])} at {found[0][2]}, the median "
            f"{money(median, median)}. {evidence_sentence(len(found))} Room rates and group platters are "
            "not counted."
        ),
        "status": "third_party_listed",
        "source": page_source,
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


def subpages(text: str, page: str) -> list[str]:
    """A region page keeps its listings on the district pages it links to."""
    wanted = []
    for key in ("districts", "cities", "regions", "other destinations"):
        block = sections(text).get(key, "")
        for link in re.findall(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]", block):
            name = link.strip()
            if name and not re.search(r"^(File|Image|Category):", name, re.I) and name not in wanted:
                wanted.append(name)
    return wanted[:6]


def collect(city: str, origin: str, station: str | None = None, trains: list[str] | None = None,
            follow: bool = True) -> dict:
    origin_code = ORIGIN_CODES.get(origin.lower(), "")
    try:
        text, url = fetch(city)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as error:
        return {"city": city, "status": "refused", "reason": f"the page could not be read ({error})",
                "missing": list(REQUIRED), "collector": COLLECTOR_VERSION}
    sources = [(sections(text), url)]
    listing_count = sum(len(listings(sources[0][0].get(key, ""))) for key in ("see", "do", "eat", "sleep"))
    followed: list[str] = []
    if follow and listing_count < 2:
        for name in subpages(text, url):
            try:
                sub_text, sub_url = fetch(name)
            except Exception:
                continue
            followed.append(sub_url)
            sources.append((sections(sub_text), sub_url))

    gates: dict[str, dict] = {}
    missing: list[str] = []

    transport, why = transport_line(trains or [], station or "", origin_code, origin, city)
    gates["transport"] = {"ok": bool(transport), "reason": why, "line": transport, "station": station}
    if not transport:
        missing.append(f"transport: {why}")

    def first(pick):
        for parts, page_url in sources:
            line, why = pick(parts, page_url)
            if line:
                return line, ""
        return None, why

    stay, why = first(lambda parts, page_url: stay_line(parts.get("sleep", ""), page_url))
    gates["stays"] = {"ok": bool(stay), "reason": why, "line": stay}
    if not stay:
        missing.append(f"stays: {why}")

    food, why = first(lambda parts, page_url: food_line(parts.get("eat", "") + "\n" + parts.get("drink", ""), page_url))
    gates["food"] = {"ok": bool(food), "reason": why, "line": food}
    if not food:
        missing.append(f"food: {why}")

    local, why = first(lambda parts, page_url: local_line(parts.get("get around", ""), page_url))
    gates["local_transport"] = {"ok": bool(local), "reason": why, "line": local}
    if not local:
        missing.append(f"local_transport: {why}")

    sights, why = [], ""
    for parts, page_url in sources:
        sights, why = sightseeing_lines([parts.get("see", ""), parts.get("do", "")], page_url)
        if sights:
            break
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
            "station": station,
            "page": url,
            "pages_followed": followed,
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
    parser.add_argument("--station", help="the destination's station code, e.g. MAQ")
    parser.add_argument("--trains", help="comma-separated train numbers that serve the pair")
    parser.add_argument("--no-follow", action="store_true", help="do not follow district subpages")
    parser.add_argument("--write", action="store_true", help="write the candidate or refusal to backend/data/budget/candidates")
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    refused = 0
    for city in args.city:
        record = collect(
            city,
            args.origin,
            station=args.station,
            trains=[t for t in (args.trains or "").split(",") if t.strip()],
            follow=not args.no_follow,
        )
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
