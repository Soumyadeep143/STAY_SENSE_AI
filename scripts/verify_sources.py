"""Re-read every cited page and say what happened to the figure it supplied.

A figure whose page changed is more dangerous than one whose page vanished: a vanished
page looks broken, a changed page looks fine. So each figure is classified as

  unchanged   the page still carries the numbers the record quotes
  changed     the page reads, but the numbers it supplied are no longer on it
  withdrawn   the page is gone (404/410)
  unreadable  the page could not be read at all

Nothing here edits a record. A changed figure keeps its old value and its old read date
until a person or a rebuild accepts the new one, because a silent update is the same
failure as a silent staleness in the other direction.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COSTS = ROOT / "backend/data/budget/india-trip-costs.json"
HOURS = ROOT / "backend/data/budget/opening-hours.json"
OUT = ROOT / "backend/data/budget/verification.json"
UA = "StaySense/1.0 (source re-verification; contact: staysense)"


def numbers(text: str) -> list[str]:
    """The digits a quoted figure actually turns on, so a page can be searched for them."""
    return [token.replace(",", "") for token in re.findall(r"[0-9][0-9,]*", text or "")]


def page_text(url: str) -> tuple[str | None, str]:
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read().decode("utf-8", "ignore"), ""
    except urllib.error.HTTPError as error:
        if error.code in (404, 410):
            return None, "withdrawn"
        return None, f"unreadable (HTTP {error.code})"
    except Exception as error:  # network, DNS, timeout
        return None, f"unreadable ({error})"


def classify(url: str, quotes: list[str]) -> dict:
    body, failure = page_text(url)
    if body is None:
        status = "withdrawn" if failure == "withdrawn" else "unreadable"
        return {"url": url, "status": status, "detail": failure, "figures": []}
    flat = re.sub(r"<[^>]+>", " ", body)
    flat = flat.replace(",", "")
    figures = []
    for quote in quotes:
        wanted = numbers(quote)
        if not wanted:
            continue
        # A number only counts when it stands on its own: "765" inside "1765" or a phone
        # number is not the figure the record quotes.
        found = all(re.search(r"(?<![0-9])" + re.escape(token) + r"(?![0-9])", flat) for token in wanted)
        figures.append({"quote": quote, "status": "unchanged" if found else "changed"})
    status = "changed" if any(figure["status"] == "changed" for figure in figures) else "unchanged"
    return {"url": url, "status": status, "detail": "", "figures": figures}


def cited_pages() -> dict[str, set[str]]:
    """Every page the records cite, with the figures they took from it."""
    pages: dict[str, set[str]] = {}
    costs = json.loads(COSTS.read_text())
    for record in costs["destinations"].values():
        for section in ("transport", "stays", "sightseeing"):
            for entry in record.get(section, []):
                url = (entry.get("source") or {}).get("url")
                if not url:
                    continue
                for item in entry.get("published", []):
                    if not item.get("text"):
                        continue
                    # A figure read from its own page is verified against that page.
                    figure_url = (item.get("source") or {}).get("url") or url
                    pages.setdefault(figure_url, set()).add(item["text"])
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            entry = record.get(key) or {}
            url = (entry.get("source") or {}).get("url")
            for item in entry.get("published", []):
                if not item.get("text"):
                    continue
                figure_url = (item.get("source") or {}).get("url") or url
                if figure_url:
                    pages.setdefault(figure_url, set()).add(item["text"])
    if HOURS.exists():
        for entry in json.loads(HOURS.read_text()).get("hours", {}).values():
            url = (entry.get("source") or {}).get("url")
            if url and entry.get("hours"):
                pages.setdefault(url, set()).add(entry["hours"])
    return pages


def unpriced_lines() -> list[dict]:
    """A line with no published figure cannot be verified, so it is reported, never passed."""
    out = []
    costs = json.loads(COSTS.read_text())
    for destination_id, record in costs["destinations"].items():
        for section in ("transport", "stays", "sightseeing"):
            for entry in record.get(section, []) or []:
                if not entry.get("published"):
                    out.append({
                        "destination": destination_id,
                        "section": section,
                        "label": entry.get("label", ""),
                        "status": "unpriced",
                        "reason": entry.get("basis", "no published figure on this line"),
                    })
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            entry = record.get(key) or {}
            if entry and not entry.get("published"):
                out.append({"destination": destination_id, "section": key, "label": key,
                            "status": "unpriced", "reason": entry.get("basis", "")})
    return out


def main() -> int:
    pages = cited_pages()
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda item: classify(item[0], sorted(item[1])), pages.items()))
    counts: dict[str, int] = {}
    for result in results:
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    unpriced = unpriced_lines()
    counts["unpriced"] = len(unpriced)
    OUT.write_text(json.dumps({
        "checked_at": checked_at,
        "counts": counts,
        "pages": {result["url"]: result for result in results},
        "unpriced": unpriced,
    }, indent=2) + "\n")
    for result in sorted(results, key=lambda item: item["status"]):
        flag = result["status"].upper()
        changed = [figure["quote"] for figure in result["figures"] if figure["status"] == "changed"]
        print(f"{flag:11} {result['url'][:88]}" + (f"  changed: {changed[:2]}" if changed else ""))
    for line in unpriced:
        print(f"{'UNPRICED':11} {line['destination']} · {line['section']}: {line['reason'][:70]}")
    print(f"\n{len(results)} pages: " + ", ".join(f"{key} {value}" for key, value in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
