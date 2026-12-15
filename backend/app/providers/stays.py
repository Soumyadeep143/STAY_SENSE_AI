"""Accommodation provider adapter.

Property photography, room rates and availability only come from an approved
partnership (Booking.com Demand API, Expedia Rapid Lodging or Duffel Stays).
Until one exists this adapter reports that plainly, and the product shows the
sample catalogue and area photographs instead of a property photo or a live rate.
"""

from __future__ import annotations

import os

PROVIDER = "accommodation"
ENV_VAR = "STAY_PROVIDER_API_KEY"


def stays_status() -> dict:
    if not os.environ.get(ENV_VAR, "").strip():
        return {
            "provider": PROVIDER,
            "status": "unavailable",
            "code": "no_provider_partnership",
            "requires": ENV_VAR,
            "message": "No accommodation provider agreement is in place, so property photos, room rates and availability are not shown.",
            "would_return": ["property photographs", "room types and rates", "cancellation policy", "availability"],
        }
    return {
        "provider": PROVIDER,
        "status": "configured",
        "code": "key_present",
        "requires": ENV_VAR,
        "message": "A stay provider key is configured; property data would be served per property with the provider named as its source.",
        "would_return": ["property photographs", "room types and rates", "cancellation policy", "availability"],
    }


def stays_lookup(property_id: str) -> dict:
    """One property lookup, or an unavailable record naming the reason."""
    status = stays_status()
    if status["status"] != "configured":
        return {"provider": PROVIDER, "status": "unavailable", "code": status["code"],
                "message": status["message"], "property_id": property_id, "results": []}
    return {"provider": PROVIDER, "status": "unavailable", "code": "adapter_not_implemented",
            "message": "A key is present but no provider client is implemented yet; no property data is returned.",
            "property_id": property_id, "results": []}
