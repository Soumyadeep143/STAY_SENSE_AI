"""What the last re-read of a cited page found.

The status is carried onto the figure itself, because a page that changed is invisible
otherwise: the number still looks sourced. A changed figure keeps its old value and its
old read date - nothing here rewrites a record.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/budget/verification.json"

LABELS = {
    "changed": "Source changed since we read it",
    "withdrawn": "Source withdrawn",
    "unreadable": "Source could not be re-read",
    "unchanged": "Re-read, figure still on the page",
    "not_checked": "Not re-read yet",
    "unpriced": "No published figure to re-read",
}


@lru_cache(maxsize=1)
def load() -> dict:
    if not DATA.exists():
        return {"checked_at": None, "pages": {}}
    return json.loads(DATA.read_text())


def for_url(url: str | None) -> dict:
    if not url:
        return {"status": "not_checked", "checked_at": None, "label": LABELS["not_checked"], "changed_figures": []}
    entry = load().get("pages", {}).get(url)
    if not entry:
        return {"status": "not_checked", "checked_at": None, "label": LABELS["not_checked"], "changed_figures": []}
    status = entry.get("status", "not_checked")
    return {
        "status": status,
        "checked_at": load().get("checked_at"),
        "label": LABELS.get(status, LABELS["not_checked"]),
        "changed_figures": [figure["quote"] for figure in entry.get("figures", []) if figure["status"] == "changed"],
    }
