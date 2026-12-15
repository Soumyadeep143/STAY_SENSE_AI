"""Tier 3: a live provider price supersedes a published figure, and says so.

The merge is deliberately small and auditable. For every cost line it asks the
live feed for a quote in that category. When a quote comes back:

* the line's amounts become the live amounts,
* ``status`` becomes ``live`` and ``evidence_tier`` becomes 3,
* the provider and the time it was read travel with the line,
* the figure it replaced is kept under ``superseded`` so nothing is silently lost.

When no feed is connected nothing changes, and the response carries the reason.
"""

from __future__ import annotations

from typing import Any, Callable

from ..providers import live_prices

TIER = 3
LIVE_STATUS = "live"


def _quote_is_usable(quote: dict | None) -> bool:
    if not quote:
        return False
    low = quote.get("amount_low_paise")
    high = quote.get("amount_high_paise")
    return isinstance(low, int) and isinstance(high, int) and 0 <= low <= high


def merge_lines(lines: list[dict], city: str, feed: Callable[[str, str], dict | None] | None = None) -> tuple[list[dict], list[str]]:
    """Return (lines with live quotes applied, categories that were superseded)."""
    # Always ask the provider adapter; it is the adapter that knows whether a feed
    # exists, so a missing agreement can never be mistaken for "no quote needed".
    feed = feed or live_prices.quote
    merged, replaced = [], []
    for line in lines:
        category = line.get("category", "")
        quote = feed(city, category)
        if not _quote_is_usable(quote):
            merged.append(line)
            continue
        replaced.append(category)
        merged.append({
            **line,
            "amount_low_paise": quote["amount_low_paise"],
            "amount_high_paise": quote["amount_high_paise"],
            "status": LIVE_STATUS,
            "evidence_tier": TIER,
            "provider": quote.get("provider", live_prices.PROVIDER),
            "retrieved_at": quote.get("retrieved_at", ""),
            "basis": quote.get("basis") or f"Live price from {quote.get('provider', live_prices.PROVIDER)}, read {quote.get('retrieved_at', 'now')}.",
            "superseded": {
                "status": line.get("status"),
                "evidence_tier": line.get("evidence_tier"),
                "amount_low_paise": line.get("amount_low_paise"),
                "amount_high_paise": line.get("amount_high_paise"),
                "basis": line.get("basis"),
            },
        })
    return merged, replaced


def merge_plan(plan: dict, city: str, feed: Callable[[str, str], dict | None] | None = None) -> dict:
    """Apply live quotes to a plan's cost lines and report which tier each line is."""
    lines = plan.get("lines") or []
    merged, replaced = merge_lines(lines, city, feed)
    status = live_prices.status()
    tiers_used = sorted({line.get("evidence_tier", 1) for line in merged if line.get("evidence_tier")}) or [1]
    return {
        **plan,
        "lines": merged,
        "live": {
            **status,
            "applied": bool(replaced),
            "categories": replaced,
            "note": (
                f"Live prices from {status['provider']} replace the published figures for: {', '.join(replaced)}."
                if replaced
                else "No live price applies; every figure below is a dated public listing."
            ),
        },
        "tiers_used": tiers_used,
    }


def status_block() -> dict[str, Any]:
    return live_prices.status()
