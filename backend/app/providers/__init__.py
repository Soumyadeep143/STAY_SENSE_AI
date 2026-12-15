"""Provider adapters.

An adapter exists so a licensed feed can be switched on without inventing data.
Each one reports its own status; nothing here fabricates a photo, a rating, an
opening time, a room or a price.
"""
from .places import places_status, places_lookup  # noqa: F401
from .stays import stays_status, stays_lookup  # noqa: F401
from . import imagery  # noqa: F401

def provider_status():
    return {"places": places_status(), "stays": stays_status()}
