import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

path = Path(__file__).resolve().parents[2] / 'api' / 'index.py'
spec = importlib.util.spec_from_file_location('staysense_catalog_adapter', path)
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
client = TestClient(adapter.app)


def test_catalog_is_real_and_filters_prices():
    cities = client.get('/api/v1/travel/locations/cities').json()['cities']
    assert 'Bangkok' in cities and 'Kyoto' in cities
    data = client.post('/api/v1/travel/search/advanced', json={'city':'Bangkok','max_price':30}).json()
    assert data['hotels']
    assert 'area_safety' not in data['hotels'][0] and 'review_summary' not in data['hotels'][0]
    assert all(r['city'] == 'Bangkok' and float(r['price_usd']) <= 30 for r in data['hotels'])


def test_adapter_handles_rewritten_paths_and_query_fields():
    result = client.get('/api/index?__route=locations/areas&country=Japan&city=Kyoto')
    assert result.status_code == 200 and result.json()['areas']


def test_adapter_does_not_expose_unconfigured_agents_or_internal_stats():
    for path in ('/api/v1/travel/stats','/api/v1/travel/analyze','/api/v1/agents/status'):
        assert client.get(path).status_code == 404
    assert client.post('/api/v1/travel/search/advanced',json={'max_price':'bad'}).status_code == 422
