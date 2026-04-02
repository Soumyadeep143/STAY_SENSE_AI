import re
from app.core.constants import DEFAULT_LOCATION


def extract_intent(query: str, location_override: str = None):
    if not isinstance(query, str):
        query = str(query)

    text = query.strip().lower()
    intent = {
        "location": DEFAULT_LOCATION,
        "persona": "general",
        "priority": []
    }

    if location_override:
        intent["location"] = location_override.strip()
    else:
        match = re.search(r"\b(?:near|in|around|at)\s+(.+)", text)
        if match:
            candidate = match.group(1)
            candidate = re.split(
                r"\b(?:for|with|around|nearby|cheap|safe|luxury|family|female|male|couples)\b",
                candidate,
                maxsplit=1
            )[0]
            candidate = candidate.strip(" ?!.,")
            if candidate:
                intent["location"] = candidate

    if "female" in text:
        intent["persona"] = "solo_female"
        intent["priority"].append("safety")

    if "family" in text:
        intent["persona"] = "family"

    if "safe" in text:
        intent["priority"].append("safety")

    if "cheap" in text or "budget" in text:
        intent["priority"].append("price")

    return intent
