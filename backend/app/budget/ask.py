"""Read a trip request written in plain words.

This module only extracts what the traveller said. It never estimates a cost,
never rounds a budget and never fills a number it did not read: every value it
returns carries the phrase it came from, so the page can show its reading back
to the traveller before the engine prices anything.

The engine in ``engine.py`` remains the only thing that does arithmetic.
"""

from __future__ import annotations

import re
from functools import lru_cache

from . import engine

NUMBER_WORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7,
    'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12, 'a': 1,
    'an': 1, 'single': 1, 'couple': 2,
}

ALIASES = {
    'bangalore': 'Bengaluru', 'bengaluru': 'Bengaluru', 'blr': 'Bengaluru',
    'mysore': 'Mysuru', 'mysuru': 'Mysuru', 'hampi': 'Hampi',
    'manali': 'Manali', 'coorg': 'Madikeri (Coorg)', 'madikeri': 'Madikeri (Coorg)',
    'kodagu': 'Madikeri (Coorg)',
}

PREFERENCE_WORDS = {
    'train': 'trains', 'rail': 'trains', 'flight': 'flights', 'fly': 'flights',
    'bus': 'bus', 'beach': 'beaches', 'mountain': 'mountains', 'hill': 'hills',
    'trek': 'trekking', 'adventure': 'adventure', 'nature': 'nature',
    'shopping': 'shopping', 'nightlife': 'nightlife', 'culture': 'culture',
    'temple': 'temples', 'food': 'food', 'street food': 'street food',
    'cheap': 'lowest cost', 'budget': 'lowest cost', 'affordable': 'lowest cost',
    'comfort': 'comfort', 'luxury': 'comfort', 'hostel': 'hostels',
    'homestay': 'homestays', 'hotel': 'hotels',
}


@lru_cache(maxsize=1)
def _destinations() -> dict:
    return engine.destinations()


@lru_cache(maxsize=1)
def _origins() -> dict:
    return engine.load_costs()['origins']


@lru_cache(maxsize=1)
def _known_places() -> dict:
    """Every way a place is written -> the name the product displays."""
    known = dict(ALIASES)
    for origin in _origins().values():
        known[origin['name'].lower()] = origin['name']
    for destination in _destinations().values():
        known[destination.name.lower()] = destination.name
    return known


@lru_cache(maxsize=1)
def _destination_ids() -> dict:
    return {destination.name.lower(): key for key, destination in _destinations().items()}


@lru_cache(maxsize=1)
def _destination_names() -> dict:
    """Canonical destination name -> destination id, from the priced dataset."""
    return {destination.name.lower(): key for key, destination in _destinations().items()}


@lru_cache(maxsize=1)
def _origin_names() -> dict:
    return {origin['name'].lower(): key for key, origin in _origins().items()}


def _number(token: str) -> int | None:
    token = token.strip().lower()
    if token.isdigit():
        return int(token)
    return NUMBER_WORDS.get(token)


def _rupees(text: str) -> tuple[int | None, str | None]:
    patterns = (
        r'₹\s*([\d,]+(?:\.\d+)?)',
        r'\brs\.?\s*([\d,]+(?:\.\d+)?)',
        r'([\d,]+(?:\.\d+)?)\s*(?:rupees|inr|rs)\b',
        r'budget(?:\s+is|\s+of|\s*:)?\s*₹?\s*([\d,]+(?:\.\d+)?)',
        r'([\d,]+(?:\.\d+)?)\s*(?:k|thousand)\b',
        r'\b(?:for|in|under|within|around|about|upto|up to|total)\s+₹?\s*([\d,]{3,})',
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            continue
        raw = match.group(1).replace(',', '')
        try:
            value = float(raw)
        except ValueError:
            continue
        if re.search(r'\d\s*(?:k|thousand)\b', match.group(0), flags=re.IGNORECASE):
            value *= 1000
        amount = int(round(value))
        if 100 <= amount <= 10_000_000:
            return amount, match.group(0).strip(' ,.;')
    return None, None


def _travellers(text: str) -> tuple[int | None, str | None]:
    if re.search(r'\b(solo|alone|by myself|just me)\b', text, flags=re.IGNORECASE):
        return 1, 'solo'
    pair = re.search(r'\b(couple|my wife|my husband|my partner|my friend|my buddy|with a friend|with one friend|and a friend)\b', text, flags=re.IGNORECASE)
    if pair:
        return 2, pair.group(0)
    match = re.search(
        r'(?:with\s+|we are\s+|we\'re\s+|group of\s+)?(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s*'
        r'(friends|people|persons|travellers|travelers|adults|of us|guys)\b',
        text, flags=re.IGNORECASE,
    )
    if not match:
        # "for 2" says how many are travelling, but "for 3 days" says how long.
        match = re.search(
            r'\bfor\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b'
            r'(?!\s*(?:days?|nights?|hours?|weeks?|months?|people\b))',
            text, flags=re.IGNORECASE,
        )
        if not match:
            return None, None
        count = _number(match.group(1))
        if count is not None and 1 <= count <= 12:
            return count, match.group(0).strip()
        return None, None
    count = _number(match.group(1))
    if count is None:
        return None, None
    # "with three friends" counts the speaker as well; "3 people" already does.
    if match.group(2).lower() == 'friends':
        count += 1
    if 1 <= count <= 12:
        return count, match.group(0).strip()
    return None, None


def _days(text: str) -> tuple[int | None, str | None, str | None]:
    """Return (days, phrase, basis). Nights are read as nights + 1 days."""
    match = re.search(
        r'(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s*(days?|nights?)\b',
        text, flags=re.IGNORECASE,
    )
    if not match:
        return None, None, None
    count = _number(match.group(1))
    if count is None:
        return None, None, None
    basis = 'nights' if match.group(2).lower().startswith('night') else 'days'
    days = count + 1 if basis == 'nights' else count
    return max(2, min(days, 21)), match.group(0).strip(), basis


def _cities(text: str) -> list[tuple[str, str, int]]:
    """Every known place mentioned, in the order it appears."""
    known = _known_places()
    found = []
    for token, canonical in known.items():
        for match in re.finditer(rf'\b{re.escape(token)}\b', text, flags=re.IGNORECASE):
            found.append((match.start(), canonical, match.group(0)))
    found.sort()
    seen, places = set(), []
    for position, canonical, phrase in found:
        if canonical in seen:
            continue
        seen.add(canonical)
        places.append((canonical, phrase, position))
    return places


def _canonical(phrase: str) -> str:
    """Match a written place name to the dataset, or keep what was written."""
    cleaned = ' '.join(phrase.split()).strip(' ,.;:')
    key = cleaned.lower()
    if key in ALIASES:
        return ALIASES[key]
    if key in _origin_names():
        return _origin_names()[key].title()
    if key in _destination_names():
        return next(destination.name for destination in _destinations().values() if destination.id == _destination_names()[key])
    return cleaned.title()


NOT_A_PLACE = {
    'go', 'going', 'travel', 'travelling', 'traveling', 'trip', 'visit', 'reach', 'see',
    'plan', 'head', 'fly', 'drive', 'stay', 'book', 'spend', 'be', 'get', 'take', 'have',
    'do', 'it', 'the', 'a', 'an', 'my', 'our', 'there', 'here', 'somewhere', 'anywhere',
}

PLACE_WORD = r"[A-Z][\w.'-]*(?:\s[A-Z][\w.'-]*)?"
PLACE_STOP = r'(?=\s+(?:for|with|in|on|and|budget|from|about|by|at|to|via)\b|[.,;!?]|$)'


def _written_place(text: str, keyword: str) -> tuple[str, str] | None:
    """A capitalised place written after 'to' or 'from', known to the dataset or not."""
    match = re.search(rf'\b{keyword}\s+({PLACE_WORD}){PLACE_STOP}', text)
    if not match:
        return None
    phrase = ' '.join(match.group(1).split())
    if phrase.lower() in NOT_A_PLACE:
        return None
    return _canonical(phrase), phrase


def _first_capitalised_place(text: str) -> tuple[str, str] | None:
    """Last resort: a capitalised word the dataset does not know, written as a place."""
    for match in re.finditer(r"\b([A-Z][\w.'-]{2,})\b", text):
        token = match.group(1)
        if token.lower() in NOT_A_PLACE or token.lower() in _origin_names():
            continue
        return _canonical(token), token
    return None


def _places_from_phrasing(text: str) -> tuple[tuple[str, str] | None, tuple[str, str] | None]:
    """Read 'from A to B' / 'to B' as written, even for a place the dataset lacks."""
    destination = _written_place(text, 'to') or _written_place(text, 'visit') or _written_place(text, 'in')
    origin = _written_place(text, 'from')
    return origin, destination


def parse(text: str) -> dict:
    """Extract the essentials from a request written in plain words."""
    text = (text or '').strip()
    reading: list[dict] = []

    places = _cities(text)
    origin = destination = None
    origin_phrase = destination_phrase = None
    written_origin, written_destination = _places_from_phrasing(text)
    if not written_destination:
        written_destination = _first_capitalised_place(text)
    if written_destination:
        destination, destination_phrase = written_destination
        if written_origin:
            origin, origin_phrase = written_origin
    elif len(places) >= 2:
        origin, origin_phrase = places[0][0], places[0][1]
        destination, destination_phrase = places[1][0], places[1][1]
    elif len(places) == 1:
        only, phrase = places[0][0], places[0][1]
        if only.lower() in _origin_names() and re.search(r'\bfrom\b', text, flags=re.IGNORECASE):
            origin, origin_phrase = only, phrase
        else:
            destination, destination_phrase = only, phrase
    if origin:
        reading.append({'field': 'origin', 'value': origin, 'phrase': origin_phrase or origin})
    if destination:
        reading.append({'field': 'destination', 'value': destination, 'phrase': destination_phrase or destination})

    budget, budget_phrase = _rupees(text)
    if budget:
        reading.append({'field': 'budget', 'value': budget, 'phrase': budget_phrase})

    travellers, travellers_phrase = _travellers(text)
    if travellers:
        reading.append({'field': 'travellers', 'value': travellers, 'phrase': travellers_phrase})

    days, days_phrase, basis = _days(text)
    if days:
        reading.append({'field': 'days', 'value': days, 'phrase': days_phrase, 'basis': basis})

    preferences = []
    lowered = text.lower()
    for word, label in PREFERENCE_WORDS.items():
        if re.search(rf'\b{re.escape(word)}s?\b', lowered) and label not in preferences:
            preferences.append(label)

    return {
        'origin': origin,
        'destination': destination,
        'budget': budget,
        'travellers': travellers,
        'days': days,
        'preferences': preferences,
        'reading': reading,
        'duration_basis': basis,
    }


def _question(missing: str, parsed: dict) -> dict:
    if missing == 'destination':
        priced = ', '.join(destination.name for destination in _destinations().values())
        return {
            'field': 'destination',
            'text': f'Which destination? The engine prices {priced} today.',
        }
    if missing == 'budget':
        return {
            'field': 'budget',
            'text': 'What is the total budget in rupees for the whole group? The engine compares it with the documented cost, not with an average.',
        }
    if missing == 'travellers':
        return {'field': 'travellers', 'text': 'How many people are travelling, including you?'}
    return {'field': 'days', 'text': 'How many days is the trip?'}


MISSING_ORDER = ('destination', 'budget', 'travellers', 'days')


def interpret(text: str) -> dict:
    """Read a request and either ask for the next missing detail or price it."""
    parsed = parse(text)
    if not parsed['origin']:
        # The dataset has one origin with published fares; say so rather than
        # inventing a distance for a city it has never priced.
        origins = _origins()
        if len(origins) == 1:
            only = next(iter(origins.values()))
            parsed['origin'] = only['name']
            parsed['reading'].insert(0, {
                'field': 'origin',
                'value': only['name'],
                'phrase': 'the only origin with published fares',
            })
            parsed['origin_assumed'] = True

    for field in MISSING_ORDER:
        if not parsed[field]:
            return {
                'status': 'needs_more',
                'understood': {key: parsed[key] for key in ('origin', 'destination', 'budget', 'travellers', 'days', 'preferences')},
                'reading': parsed['reading'],
                'question': _question(field, parsed),
            }

    origins = _origins()
    if parsed['origin'].lower() not in {origin['name'].lower() for origin in origins.values()}:
        return {
            'status': 'unknown_origin',
            'understood': {key: parsed[key] for key in ('origin', 'destination', 'budget', 'travellers', 'days', 'preferences')},
            'reading': parsed['reading'],
            'note': f'Published fares start from {", ".join(origin["name"] for origin in origins.values())}, so a trip from {parsed["origin"]} cannot be priced yet.',
        }

    priced = {destination.name.lower(): destination for destination in _destinations().values()}
    if parsed['destination'].lower() not in priced:
        return {
            'status': 'unknown_destination',
            'understood': {key: parsed[key] for key in ('origin', 'destination', 'budget', 'travellers', 'days', 'preferences')},
            'reading': parsed['reading'],
            'note': f'{parsed["destination"]} has no cost record in the dataset, so the engine will not price it.',
            'alternatives': [
                {
                    'name': destination.name,
                    'starting_price': engine.starting_price(destination),
                    'missing_data': destination.missing,
                }
                for destination in _destinations().values()
            ],
        }

    request = {
        'origin': parsed['origin'],
        'destination': _destination_ids()[parsed['destination'].lower()],
        'budget': {'amount': parsed['budget'], 'scope': 'total'},
        'travellers': parsed['travellers'],
        'days': parsed['days'],
        'currency': 'INR',
    }
    try:
        plan = engine.plan_trip(request)
    except engine.BudgetError as error:
        return {
            'status': 'cannot_price',
            'understood': {key: parsed[key] for key in ('origin', 'destination', 'budget', 'travellers', 'days', 'preferences')},
            'reading': parsed['reading'],
            'note': str(error),
        }
    return {
        'status': 'success',
        'understood': {key: parsed[key] for key in ('origin', 'destination', 'budget', 'travellers', 'days', 'preferences')},
        'reading': parsed['reading'],
        'request': request,
        'plan': plan,
    }
