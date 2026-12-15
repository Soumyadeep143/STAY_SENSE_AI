"""Google Places adapter, off until a key exists.

With GOOGLE_PLACES_API_KEY set, `places_lookup` performs the Places API (New)
text search and returns photos, opening hours and ratings with the provider named
as their source. Without a key it returns an unavailable record with the reason,
and the product shows no place photo, hour or rating at all.

`places_lookup` has not been exercised against a live key: no key exists for this
deployment, so the network path is written but unproven. The tests cover only the
unavailable branch, which is the branch this deployment serves.
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

PROVIDER = "google_places"
ENV_VAR = "GOOGLE_PLACES_API_KEY"
ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
FIELDS = "places.displayName,places.formattedAddress,places.rating,places.userRatingCount,places.regularOpeningHours,places.photos"


def _key() -> str:
    return os.environ.get(ENV_VAR, "").strip()


def places_status() -> dict:
    if not _key():
        return {
            "provider": PROVIDER,
            "status": "unavailable",
            "code": "provider_not_configured",
            "requires": ENV_VAR,
            "message": "No Google Places key is configured, so place photos, opening hours and ratings are not shown.",
            "would_return": ["photo references", "opening hours", "rating and review count"],
        }
    return {
        "provider": PROVIDER,
        "status": "configured",
        "code": "key_present",
        "requires": ENV_VAR,
        "message": "A Google Places key is configured. Place lookups run per query and every result carries the provider as its source.",
        "would_return": ["photo references", "opening hours", "rating and review count"],
    }


def places_lookup(query: str, *, timeout: int = 8) -> dict:
    """One place lookup. Returns provider data, or an unavailable record with a reason."""
    key = _key()
    if not key:
        return {"provider": PROVIDER, "status": "unavailable", "code": "provider_not_configured",
                "message": places_status()["message"], "results": []}
    body = json.dumps({"textQuery": query}).encode()
    request = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                     headers={"Content-Type": "application/json",
                                              "X-Goog-Api-Key": key,
                                              "X-Goog-FieldMask": FIELDS})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except Exception as error:  # noqa: BLE001 - the caller needs a reason, not a traceback
        return {"provider": PROVIDER, "status": "error", "code": "provider_request_failed",
                "message": f"The places provider did not answer: {type(error).__name__}.", "results": []}
    results = []
    for place in payload.get("places", []):
        results.append({
            "name": place.get("displayName", {}).get("text", ""),
            "address": place.get("formattedAddress", ""),
            "rating": place.get("rating"),
            "rating_count": place.get("userRatingCount"),
            "hours": (place.get("regularOpeningHours") or {}).get("weekdayDescriptions", []),
            "photo_references": [photo.get("name") for photo in place.get("photos", [])],
            "source": {"kind": "provider", "provider": PROVIDER, "query": urllib.parse.quote(query)},
        })
    return {"provider": PROVIDER, "status": "ok", "code": "provider_answered", "results": results}
