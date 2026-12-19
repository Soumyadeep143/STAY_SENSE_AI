"""Portable ASGI entry point for the existing CSV catalog handlers only.

The self-hosted FastAPI application and agent routes remain unchanged. The
public read-only catalog does not expose the agent or internal route surface.
"""
import hashlib
import json
import math
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from fastapi import FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.api.v1.gemini_endpoints import (
    AdvancedSearchRequest,
    advanced_search,
    get_areas,
    get_cities,
)
from app.accounts.routes import router as accounts_router
from app.budget import BudgetError, cost_sources, plan_trip
from app.providers import imagery as licensed_imagery
from app.providers import provider_status
from app.budget.engine import destinations as budget_destinations
from app.services.dynamic_data_loader import get_data_loader

catalog = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
catalog.include_router(accounts_router)
CATALOG_DATA = Path(__file__).resolve().parents[1] / 'backend' / 'data' / 'raw'


@lru_cache(maxsize=1)
def sample_source():
    source = json.loads((CATALOG_DATA / 'catalog-source.json').read_text(encoding='utf-8'))
    actual = hashlib.sha256((CATALOG_DATA / 'hotels.csv').read_bytes()).hexdigest()
    if source['source_sha256'] != actual:
        raise HTTPException(503, 'Catalog provenance mismatch.')
    return source


@catalog.get('/api/v1/travel/catalog/source')
async def catalog_source():
    return {'status': 'ok', 'source': sample_source(), 'live_provider': {'status': 'not_configured'}}


@catalog.get('/api/v1/travel/live/status')
async def live_status():
    return JSONResponse(
        {'status': 'unavailable', 'code': 'live_provider_not_configured', 'message': 'Live prices and availability are not offered.', 'source': None},
        status_code=503,
        headers={'Cache-Control': 'no-store'},
    )


PUBLIC_STAY_FIELDS = ('hotel_name', 'city', 'country', 'area', 'price_usd', 'rating', 'room_type', 'amenities', 'english_friendly', 'family_friendly')


class PublicSearch(AdvancedSearchRequest):
    model_config = ConfigDict(allow_inf_nan=False, extra='forbid')
    city: str = Field(min_length=1, max_length=100)
    country: str | None = Field(default=None, max_length=100)
    area: str | None = Field(default=None, max_length=100)
    room_type: str | None = Field(default=None, max_length=30)
    min_price: float | None = Field(default=None, ge=0, le=100_000)
    max_price: float | None = Field(default=None, ge=0, le=100_000)
    min_rating: float | None = Field(default=None, ge=0, le=10)
    search_terms: None = None
    solo_female_safe: None = None

    @model_validator(mode='after')
    def coherent_filters(self):
        self.city = self.city.strip()
        if not self.city or (self.min_price is not None and self.max_price is not None and self.min_price > self.max_price):
            raise ValueError('Invalid catalog filters.')
        return self


def numeric(value):
    try:
        converted = float(value)
        return converted if math.isfinite(converted) else None
    except (ValueError, TypeError):
        return None

def valid_stay(stay):
    rating = numeric(stay.get('rating'))
    nightly = numeric(stay.get('price_usd'))
    return rating is not None and nightly is not None and 0 <= rating <= 10 and nightly >= 0 and bool(stay.get('room_type'))

@catalog.get('/api/v1/travel/locations/cities')
async def public_cities():
    response = await get_cities(country=None)
    valid = {stay['city'] for stay in get_data_loader().get_hotels() if valid_stay(stay)}
    cities = [city for city in response['cities'] if city in valid]
    return {'status':'success', 'cities':cities, 'count':len(cities)}

@catalog.get('/api/v1/travel/locations/countries')
async def public_countries():
    # The browser's country picker calls this on mount. Without it the picker
    # rendered empty, because the request answered 404 and the component only
    # logged the error. Countries come from the same rows the search serves, so
    # the list cannot offer a country with nothing behind it.
    valid = sorted({stay['country'] for stay in get_data_loader().get_hotels()
                    if stay.get('country') and valid_stay(stay)})
    return {'status':'success', 'countries':valid, 'count':len(valid)}

@catalog.get('/api/v1/travel/locations/areas')
async def public_areas(city: str = Query(min_length=1,max_length=100), country: str = Query(default='',max_length=100)):
    response = await get_areas(city=city, country=country or None)
    valid = {stay['area'] for stay in get_data_loader().get_hotels({'country':country, 'city':city}) if valid_stay(stay)}
    areas = [area for area in response['areas'] if area in valid]
    return {'status':'success', 'areas':areas, 'count':len(areas)}

@catalog.get('/api/v1/travel/recommendations/{country}/{city}')
async def public_recommendations(country: str, city: str, min_price: float | None = None, max_price: float | None = None, solo_female: bool = False, family: bool = False):
    # The documented route the public function did not serve: it answered 404 while the
    # inventory behind it existed. It reads the same sample rows the search serves and adds
    # no model call, so a visitor gets the catalog rather than an error. Availability is
    # never claimed: every row says data_kind sample and availability not_checked.
    rows = get_data_loader().get_hotels({'country': country, 'city': city})
    hotels = []
    for stay in rows:
        if not valid_stay(stay):
            continue
        nightly, rating = numeric(stay.get('price_usd')), numeric(stay.get('rating'))
        if min_price is not None and nightly < min_price:
            continue
        if max_price is not None and nightly > max_price:
            continue
        if solo_female and str(stay.get('solo_female_safe', '')).lower() not in ('yes', 'true', '1'):
            continue
        if family and str(stay.get('family_friendly', '')).lower() not in ('yes', 'true', '1'):
            continue
        hotels.append({**{key: stay.get(key) for key in PUBLIC_STAY_FIELDS}, 'data_kind': 'sample', 'availability': 'not_checked', 'bookable': False})
    hotels.sort(key=lambda h: (-(numeric(h.get('rating')) or 0), numeric(h.get('price_usd')) or 0))
    return {
        'status': 'success' if hotels else 'no_results',
        'country': country,
        'city': city,
        'total_results': len(hotels),
        'hotels': hotels,
        'source': sample_source(),
    }


@catalog.get('/api/v1/travel/area/{country}/{city}/{area}')
async def public_area(country: str, city: str, area: str):
    # Same reason as the recommendations route: documented, previously 404. The safety score
    # is the file's own number, labelled as sample; nothing here is a live reading.
    loader = get_data_loader()
    rows = loader.get_hotels_by_area(country, city, area)
    hotels = [
        {**{key: stay.get(key) for key in PUBLIC_STAY_FIELDS}, 'data_kind': 'sample', 'availability': 'not_checked', 'bookable': False}
        for stay in rows
        if valid_stay(stay)
    ]
    safety = loader.get_area_safety_score(country, city, area)
    return {
        'status': 'success' if hotels else 'no_results',
        'location': {'area': area, 'city': city, 'country': country},
        'total_results': len(hotels),
        'hotels': hotels,
        'safety_info': safety,
        'source': sample_source(),
    }


@catalog.get('/api/v1/travel/hotels/comparison')
async def public_comparison(hotel_ids: list[str] = Query(default=[])):
    # A comparison of sample rows, with the metrics computed from the same numbers the rows
    # show. No price is presented as an offer and nothing is bookable.
    all_rows = get_data_loader().get_hotels()
    comparison = []
    for name in hotel_ids:
        stay = next((row for row in all_rows if row.get('hotel_name') == name), None)
        if stay is None or not valid_stay(stay):
            continue
        comparison.append({**{key: stay.get(key) for key in PUBLIC_STAY_FIELDS}, 'data_kind': 'sample', 'availability': 'not_checked', 'bookable': False})
    if not comparison:
        return {'status': 'no_results', 'message': 'No sample hotels matched those names.', 'comparison': []}
    prices = [numeric(row.get('price_usd')) or 0 for row in comparison]
    ratings = [numeric(row.get('rating')) or 0 for row in comparison]
    return {
        'status': 'success',
        'comparison': comparison,
        'comparison_metrics': {
            'price_range': f"${min(prices):.0f}-${max(prices):.0f}",
            'avg_rating': round(sum(ratings) / len(ratings), 2),
            'cheapest': min(comparison, key=lambda row: numeric(row.get('price_usd')) or 0).get('hotel_name'),
            'highest_rated': max(comparison, key=lambda row: numeric(row.get('rating')) or 0).get('hotel_name'),
        },
        'source': sample_source(),
    }


@catalog.post('/api/v1/travel/search/advanced')
async def public_search(request: PublicSearch):
    # A city-scoped catalog page has fewer rows than the existing handler cap.
    # Drop incomplete legacy rows instead of inferring which fields shifted.
    source = sample_source()
    result = await advanced_search(request)
    hotels = []
    for stay in result.get('hotels', []):
        if not valid_stay(stay):
            continue
        nightly, rating = numeric(stay.get('price_usd')), numeric(stay.get('rating'))
        if (request.min_rating is not None and rating < request.min_rating) or (request.min_price is not None and nightly < request.min_price) or (request.max_price is not None and nightly > request.max_price):
            continue
        hotels.append({**{key: stay.get(key) for key in PUBLIC_STAY_FIELDS}, 'data_kind': 'sample', 'availability': 'not_checked', 'bookable': False})
    return {'status': 'success' if hotels else 'no_results', 'total_results':len(hotels), 'hotels':hotels, 'source':source}


# ---------------------------------------------------------------------------
# Budget planner. Deterministic: the engine in backend/app/budget owns every
# number, and this adapter only validates the request and shapes the response.
# ---------------------------------------------------------------------------


class BudgetAmount(BaseModel):
    model_config = ConfigDict(extra='forbid')
    amount: int = Field(gt=0, le=10_000_000, description='Whole rupees')
    scope: Literal['total', 'per_person'] = 'total'


class AskRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(min_length=2, max_length=600)


class BudgetRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    origin: str = Field(min_length=1, max_length=40)
    destination: str | None = Field(default=None, max_length=40)
    budget: BudgetAmount
    travellers: int = Field(default=1, ge=1, le=12)
    days: int = Field(default=3, ge=2, le=21)
    currency: Literal['INR'] = 'INR'


def budget_error(error: BudgetError):
    return JSONResponse({'status': 'error', 'message': str(error)}, status_code=422)


@catalog.get('/api/v1/travel/plan/destinations')
async def budget_destinations_list():
    # What the engine can price today, and what each destination is missing.
    # A destination with a gap is listed with that gap rather than estimated.
    from app.budget.engine import starting_price
    from app.providers import imagery

    items = [
        {
            'id': destination.id,
            'name': destination.name,
            'region': destination.region,
            'country': destination.country,
            'distance_from_origin_km': destination.distance_km,
            'transport_options': len(destination.raw['transport']),
            'missing_data': destination.missing,
            'starting_price': starting_price(destination),
            'image': imagery.destination_image(destination.id),
        }
        for destination in budget_destinations().values()
    ]
    return {'status': 'success', 'count': len(items), 'destinations': items}


@catalog.get('/api/v1/travel/plan/cities')
async def budget_cities(q: str = '', limit: int = 20):
    # The searchable world catalogue. Every row carries the evidence tier behind
    # it, so a country-level estimate can never be shown as a city fare.
    from app.budget import catalog as world_catalog

    results = world_catalog.search(q, limit=limit)
    return {'status': 'success', 'query': q, 'count': len(results), 'cities': results, 'tiers': world_catalog.TIER_LABEL}


@catalog.get('/api/v1/travel/plan/estimate')
async def budget_country_estimate(city: str, travellers: int = 2, days: int = 3):
    # A country-level estimate for a city with no cost record of its own. Every
    # line is an Indian documented figure scaled by a published index, labelled
    # as an estimate, and travel to the country is excluded rather than guessed.
    from app.budget import estimate as country_estimate

    from app.budget import live

    result = country_estimate.estimate(city, travellers=max(1, min(travellers, 12)), days=max(2, min(days, 21)))
    if result.get('status') == 'ok':
        result = live.merge_plan(result, city)
    return JSONResponse(result, headers={'Cache-Control': 'no-store'})


@catalog.get('/api/v1/travel/plan/featured')
async def budget_featured():
    # Destination cards for the home page, each carrying its evidence tier. A
    # country estimate appears as an index and never as a starting fare.
    from app.budget import catalog as world_catalog

    cards = [
        {**card, 'image': licensed_imagery.city_image(card['name'])}
        for card in world_catalog.featured()
    ]
    return {'status': 'success', 'count': len(cards), 'cards': cards, 'tiers': world_catalog.TIER_LABEL}


@catalog.get('/api/v1/travel/plan/coverage')
async def budget_coverage():
    from app.budget import catalog as world_catalog

    return {'status': 'success', **world_catalog.coverage()}


@catalog.get('/api/v1/travel/plan/partials')
async def budget_partials():
    """Cities the collector read but could not complete: what is priced, what is missing, and what would price it.

    Read-only, and deliberately separate from the catalogue: a partial is not a destination the
    site prices end to end, and it says so wherever it appears.
    """
    import json as _json
    from pathlib import Path as _Path

    folder = _Path(__file__).resolve().parents[1] / "backend/data/budget/candidates"
    rows = []
    for path in sorted(folder.glob("*.json")):
        if path.name.startswith("_"):
            continue
        try:
            record = _json.loads(path.read_text())
        except Exception:
            continue
        if record.get("status") not in ("partial", "candidate"):
            continue
        rows.append({
            "id": record.get("id"),
            "name": record.get("name"),
            "status": record.get("status"),
            "station": (record.get("collector") or {}).get("station"),
            "gates_passed": (record.get("collector") or {}).get("gates_passed", []),
            "missing_parts": record.get("missing_parts", []),
            "next_steps": record.get("next_steps", {}),
        })
    return {"status": "success", "count": len(rows), "partials": rows}


@catalog.get('/api/v1/travel/plan/recheck')
async def budget_recheck(url: str = ''):
    """Read one cited page again and say what is on it now. Read-only: nothing is written.

    Only a page the records already cite can be re-read, so this cannot be pointed at an
    arbitrary address. It reports whether each recorded figure is still there and, when one
    is not, the numbers that appear near its label now - offered as what the page says, not
    as a replacement for the record.
    """
    from app.budget import verification as verification_provider
    import json as _json
    import re as _re
    import urllib.request as _request

    cited = set()
    for record in budget_destinations().values():
        raw = record.raw or {}
        for section in ("transport", "stays", "sightseeing"):
            for entry in raw.get(section, []) or []:
                for item in entry.get("published", []) or []:
                    source = item.get("source") or entry.get("source") or {}
                    if source.get("url"):
                        cited.add(source["url"])
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            entry = raw.get(key) or {}
            for item in entry.get("published", []) or []:
                source = item.get("source") or entry.get("source") or {}
                if source.get("url"):
                    cited.add(source["url"])
    if url not in cited:
        return {"status": "refused", "reason": "this page is not cited by any record", "url": url}
    quotes = []
    for record in budget_destinations().values():
        raw = record.raw or {}
        for section in ("transport", "stays", "sightseeing"):
            for entry in raw.get(section, []) or []:
                for item in entry.get("published", []) or []:
                    source = item.get("source") or entry.get("source") or {}
                    if source.get("url") == url and item.get("text"):
                        quotes.append({"label": item.get("label", ""), "text": item["text"]})
        for key in ("food_per_person_day", "local_transport_per_person_day"):
            entry = raw.get(key) or {}
            for item in entry.get("published", []) or []:
                source = item.get("source") or entry.get("source") or {}
                if source.get("url") == url and item.get("text"):
                    quotes.append({"label": item.get("label", ""), "text": item["text"]})
    seen = set()
    unique = []
    for quote in quotes:
        key = (quote["label"], quote["text"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(quote)
    quotes = unique
    try:
        request = _request.Request(url, headers={"User-Agent": "StaySense/1.0 (source re-read)"})
        with _request.urlopen(request, timeout=20) as response:
            body = response.read().decode("utf-8", "ignore")
    except Exception as error:
        return {"status": "unreadable", "url": url, "reason": str(error), "checked_at": None, "figures": []}
    flat = _re.sub(r"<[^>]+>", " ", body).replace(",", "")
    figures = []
    for quote in quotes:
        digits = [token.replace(",", "") for token in _re.findall(r"[0-9][0-9,]*", quote["text"])]
        present = bool(digits) and all(_re.search(r"(?<![0-9])" + _re.escape(token) + r"(?![0-9])", flat) for token in digits)
        nearby = []
        if not present:
            label_words = [word for word in _re.findall(r"[A-Za-z]{4,}", quote["label"])][:3]
            for word in label_words:
                at = flat.lower().find(word.lower())
                if at >= 0:
                    window = flat[at:at + 160]
                    nearby = _re.findall(r"(?<![0-9])([0-9]{2,5})(?![0-9])", window)[:4]
                    if nearby:
                        break
        figures.append({"label": quote["label"], "text": quote["text"], "present": present, "nearby_numbers": nearby})
    return {
        "status": "ok",
        "url": url,
        "checked_at": verification_provider.load().get("checked_at"),
        "figures": figures,
        "note": "Read now, nothing written. Numbers listed as nearby are what the page shows near the label, not a confirmed replacement.",
    }


@catalog.get('/api/v1/travel/plan/sources')
async def budget_sources():
    sources = cost_sources()
    return {'status': 'success', 'count': len(sources), 'sources': sources}


@catalog.get('/api/v1/travel/plan/providers')
async def budget_providers():
    # Each adapter says whether it is switched on and what it would return. No
    # key, no data: the page shows the reason instead of a photo or a rating.
    from app.providers import live_prices

    return {'status': 'success', 'providers': {**provider_status(), 'live_prices': live_prices.status()}}


@catalog.get('/api/v1/travel/plan/imagery')
async def budget_imagery():
    credits = licensed_imagery.all_credits()
    return {'status': 'success', 'count': len(credits), 'policy': licensed_imagery.load_imagery()['licence_policy'], 'images': credits}


@catalog.post('/api/v1/travel/plan/ask')
async def budget_ask(request: AskRequest):
    # The traveller's words are read for intent only. Every amount in the answer
    # comes from the engine, and the reading is returned so the page can show
    # which phrase each value came from.
    from app.budget import ask as trip_ask

    return JSONResponse(trip_ask.interpret(request.text), headers={'Cache-Control': 'no-store'})


@catalog.post('/api/v1/travel/plan/budget')
async def budget_plan(request: BudgetRequest):
    from app.budget import live

    try:
        plan = plan_trip(request.model_dump())
    except BudgetError as error:
        return budget_error(error)
    priced = plan.get('plan') or {}
    city = (priced.get('destination') or {}).get('name') or request.destination or request.origin
    if priced.get('lines'):
        plan['plan'] = live.merge_plan(priced, city)
    return JSONResponse(plan, headers={'Cache-Control': 'no-store'})


@catalog.exception_handler(RequestValidationError)
async def validation_error(request, _error):
    message = 'Invalid budget request.' if '/plan/' in str(request.url.path) else 'Invalid catalog filters.'
    return JSONResponse({'status': 'error', 'message': message}, status_code=422)

@catalog.exception_handler(HTTPException)
async def public_handler_error(_request, error):
    return JSONResponse({'status':'error','message':'Catalog unavailable.' if error.status_code >= 500 else 'Catalog route unavailable.'}, status_code=error.status_code)

@catalog.exception_handler(500)
async def server_error(_request, _error):
    return JSONResponse({'status': 'error', 'message': 'Catalog unavailable.'}, status_code=500)

@catalog.get('/api/v1/travel/health')
async def health():
    sample_source()
    return {'status': 'ok', 'service': 'staysense-demo-catalog', 'catalog_mode': 'sample'}

async def app(scope, receive, send):
    if scope['type'] == 'http':
        pairs = parse_qsl(scope['query_string'].decode(), keep_blank_values=True)
        if scope['path'].rstrip('/') in ('/api/index', '/api/index.py'):
            values = [value for key, value in pairs if key == '__route']
            prefixes = [value for key, value in pairs if key == '__prefix']
            if len(values) == 1:
                prefix = prefixes[0] if len(prefixes) == 1 and prefixes[0].isalpha() else 'travel'
                path = f'/api/v1/{prefix}/' + values[0].lstrip('/')
                pairs = [(k, v) for k, v in pairs if k not in ('__route', '__prefix')]
                scope = dict(scope, path=path, raw_path=path.encode(), query_string=urlencode(pairs).encode())
    await catalog(scope, receive, send)
