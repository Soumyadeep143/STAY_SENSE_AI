"""Read opening hours for each sight from the Wikivoyage page the cost record already cites.

Nothing is inferred: a sight gets hours only when the listing that matches it (by Wikidata
QID first, then by name) carries an hours field. Otherwise it is recorded as not published,
and the plan says so instead of guessing a plausible hour.
"""
from __future__ import annotations
import json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COSTS = ROOT / "backend/data/budget/india-trip-costs.json"
OUT = ROOT / "backend/data/budget/opening-hours.json"
UA = "StaySense/1.0 (opening-hours research; contact: staysense)"

PAGES = {
    "manali": "Manali", "mysore": "Mysore", "hampi": "Hampi", "coorg": "Madikeri",
    "jaipur": "Jaipur", "udaipur": "Udaipur", "varanasi": "Varanasi", "amritsar": "Amritsar",
    "rishikesh": "Rishikesh", "shimla": "Shimla", "munnar": "Munnar",
}
RETRIEVED = "2026-12-16"

def raw(page: str) -> str:
    url = f"https://en.wikivoyage.org/w/index.php?title={page}&action=raw"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8")

FIELDS = ("name|alt|url|email|address|lat|long|directions|phone|tollfree|fax|hours|price|"
          "wikidata|lastedit|content")

def listings(text: str) -> list[dict[str, str]]:
    """Every see/do listing on the page, as its own field map."""
    out = []
    for block in re.split(r"\{\{\s*(?:see|do)\s*\|", text)[1:]:
        block = block.split("}}")[0]
        fields: dict[str, str] = {}
        for part in re.split(r"\|\s*(?=(?:" + FIELDS + r")\s*=)", block):
            key, sep, value = part.partition("=")
            key = key.strip().lower()
            if sep and key in FIELDS.split("|") and key not in fields:
                fields[key] = value.strip()
        if fields.get("name"):
            out.append(fields)
    return out

def norm(value: str) -> str:
    value = re.sub(r"\(.*?\)", " ", value.lower())
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return " ".join(value.split())

def match(sight: dict, items: list[dict]) -> dict | None:
    qid = ((sight.get("coords") or {}).get("source") or {}).get("id")
    if qid:
        for item in items:
            if item.get("wikidata", "").upper() == qid.upper():
                return item
    target = norm(sight["label"])
    best, best_score = None, 0.0
    for item in items:
        name = norm(item.get("name", ""))
        if not name:
            continue
        a, b = set(target.split()), set(name.split())
        score = len(a & b) / max(1, len(a | b))
        if target in name or name in target:
            score = max(score, 0.75)
        if score > best_score:
            best, best_score = item, score
    return best if best_score >= 0.6 else None

def main() -> int:
    costs = json.loads(COSTS.read_text())
    out: dict[str, dict] = {}
    for dest_id, page in PAGES.items():
        record = costs["destinations"].get(dest_id)
        if not record:
            continue
        try:
            text = raw(page)
        except Exception as error:  # network failure is reported, never papered over
            print(f"{dest_id}: page read failed ({error})", file=sys.stderr)
            continue
        items = listings(text)
        for sight in record.get("sightseeing", []):
            item = match(sight, items)
            hours = (item or {}).get("hours", "").strip()
            entry = {
                "destination": dest_id,
                "sight": sight["id"],
                "label": sight["label"],
                "listed_as": (item or {}).get("name", ""),
                "hours": hours if hours else None,
                "hours_status": "published" if hours else "not_published",
                "source": {
                    "publisher": "Wikivoyage",
                    "url": f"https://en.wikivoyage.org/wiki/{page}",
                    "retrieved_at": RETRIEVED,
                },
            }
            out[f"{dest_id}:{sight['id']}"] = entry
            print(f"{dest_id:10} {sight['id']:34} {entry['hours_status']:14} {hours!r}")
    OUT.write_text(json.dumps({"version": 1, "retrieved_at": RETRIEVED, "hours": out}, indent=2) + "\n")
    print(f"\nwrote {OUT.relative_to(ROOT)} with {len(out)} sights")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
