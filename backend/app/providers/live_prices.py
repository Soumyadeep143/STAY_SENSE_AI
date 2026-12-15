"""A live price feed adapter, and the rule that lets it supersede published data.

Tier 3 in the evidence model is a connected provider's live price. It outranks a
city's dated record (tier 1) and a country index (tier 2) whenever it exists, and
it is always marked live with the provider named and the time it was read.

No provider agreement exists for this deployment, so the adapter reports that
plainly and nothing is superseded. The merge rule is exercised in tests with an
injected feed, so the behaviour is proven without inventing a provider or a price.
"""

from __future__ import annotations

import os

PROVIDER = "live_price_feed"
ENV_VAR = "TRAVEL_PRICE_FEED_API_KEY"

# Tests inject a feed here. It is never set in production.
_feed = None


def configure(feed) -> None:
    """Install a feed (tests, or a real client once an agreement exists)."""
    global _feed
    _feed = feed


def reset() -> None:
    global _feed
    _feed = None


def _key() -> str:
    return os.environ.get(ENV_VAR, "").strip()


def status() -> dict:
    if _feed is None and not _key():
        return {
            "provider": PROVIDER,
            "status": "unavailable",
            "code": "no_provider_agreement",
            "requires": ENV_VAR,
            "message": "No live price provider is connected, so every figure is a dated public listing and is shown as one.",
            "would_return": ["live fares", "live room rates", "live availability"],
        }
    return {
        "provider": PROVIDER,
        "status": "configured",
        "code": "feed_present",
        "requires": ENV_VAR,
        "message": "A live price feed is connected; its prices supersede published figures and are marked live.",
        "would_return": ["live fares", "live room rates", "live availability"],
    }


def quote(city: str, category: str) -> dict | None:
    """One live quote for a city and a cost category, or None when unavailable."""
    feed = _feed
    if feed is None:
        return None
    return feed(city, category)
