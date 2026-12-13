"""Portable ASGI entry point for the existing CSV catalog handlers only.

The self-hosted FastAPI application and agent routes remain unchanged. The
public read-only catalog does not expose the agent or internal route surface.
"""
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.api.v1.gemini_endpoints import router as existing_catalog

catalog = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PUBLIC_STAY_FIELDS = ('hotel_name', 'city', 'country', 'area', 'price_usd', 'rating', 'room_type', 'amenities', 'english_friendly', 'family_friendly')
allowed = {
    ('GET', '/api/v1/travel/locations/cities'),
    ('GET', '/api/v1/travel/locations/areas'),
    ('POST', '/api/v1/travel/search/advanced'),
}
for route in existing_catalog.routes:
    if any((method, '/api/v1' + route.path) in allowed and method != 'POST' for method in route.methods):
        catalog.add_api_route('/api/v1' + route.path, route.endpoint, methods=list(route.methods))

from app.api.v1.gemini_endpoints import AdvancedSearchRequest, advanced_search

@catalog.post('/api/v1/travel/search/advanced')
async def public_search(request: AdvancedSearchRequest):
    if any(value and len(value) > 100 for value in (request.city, request.country, request.area, request.room_type)):
        return JSONResponse({'status':'error','message':'Invalid catalog filters.'},status_code=422)
    result = await advanced_search(request)
    return {
        'status': result['status'],
        'total_results': result.get('total_results',0),
        'hotels': [{key: stay.get(key) for key in PUBLIC_STAY_FIELDS} for stay in result.get('hotels',[])],
    }

@catalog.exception_handler(RequestValidationError)
async def validation_error(_request, _error):
    return JSONResponse({'status': 'error', 'message': 'Invalid catalog filters.'}, status_code=422)

@catalog.exception_handler(500)
async def server_error(_request, _error):
    return JSONResponse({'status': 'error', 'message': 'Catalog unavailable.'}, status_code=500)

@catalog.get('/api/v1/travel/health')
async def health():
    return {'status': 'ok', 'service': 'staysense-demo-catalog'}

async def app(scope, receive, send):
    if scope['type'] == 'http':
        pairs = parse_qsl(scope['query_string'].decode(), keep_blank_values=True)
        if scope['path'].rstrip('/') in ('/api/index', '/api/index.py'):
            values = [value for key, value in pairs if key == '__route']
            if len(values) == 1:
                path = '/api/v1/travel/' + values[0].lstrip('/')
                pairs = [(k, v) for k, v in pairs if k != '__route']
                scope = dict(scope, path=path, raw_path=path.encode(), query_string=urlencode(pairs).encode())
    await catalog(scope, receive, send)
