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
    assert len(cities) == 68
    data = client.post('/api/v1/travel/search/advanced', json={'city':'Bangkok','max_price':30}).json()
    assert data['hotels']
    assert 'area_safety' not in data['hotels'][0] and 'review_summary' not in data['hotels'][0]
    assert all(r['city'] == 'Bangkok' and float(r['price_usd']) <= 30 for r in data['hotels'])


def test_adapter_handles_rewritten_paths_and_query_fields():
    result = client.get('/api/index?__route=locations/areas&country=Japan&city=Kyoto')
    assert result.status_code == 200 and result.json()['areas']
    areas = client.get('/api/v1/travel/locations/areas?country=Thailand&city=Bangkok').json()['areas']
    assert all(not a.isdigit() for a in areas)


def test_adapter_does_not_expose_unconfigured_agents_or_internal_stats():
    for path in ('/api/v1/travel/stats','/api/v1/travel/analyze','/api/v1/agents/status'):
        assert client.get(path).status_code == 404
    assert client.post('/api/v1/travel/search/advanced',json={'max_price':'bad'}).status_code == 422


def test_incomplete_rows_and_rating_filter_do_not_return_malformed_data():
    result = client.post('/api/v1/travel/search/advanced', json={'city':'Bangkok'}).json()
    assert result['total_results'] == 3
    assert all(0 <= float(r['rating']) <= 10 and not r['area'].isdigit() for r in result['hotels'])
    filtered = client.post('/api/v1/travel/search/advanced', json={'city':'Bangkok','min_rating':8}).json()
    assert filtered['total_results'] == 1
    assert all(float(r['rating']) >= 8 for r in filtered['hotels'])


def test_public_rate_inputs_are_bounded_and_zero_max_is_not_ignored():
    address = '/api/v1/travel/search/advanced'
    for invalid in ({'city':'Bangkok','max_price':-1},{'city':'Bangkok','min_price':80,'max_price':20},{'city':'  '},{'city':'Bangkok','min_rating':11},{'city':'Bangkok','unknown':True}):
        response = client.post(address,json=invalid)
        assert response.status_code == 422 and response.json()['message'] == 'Invalid catalog filters.'
    result = client.post(address,json={'city':'Bangkok','max_price':0}).json()
    assert {key:result[key] for key in ('status','total_results','hotels')} == {'status':'no_results','total_results':0,'hotels':[]}


def test_sample_source_fingerprint_and_live_data_separation():
    import hashlib
    source = client.get('/api/v1/travel/catalog/source').json()['source']
    assert source['timestamp_basis'] == 'last_git_commit_to_dataset_file'
    assert source['dataset_updated_at'] == '2026-04-02T13:08:30Z'
    assert source['source_sha256'] == hashlib.sha256((adapter.CATALOG_DATA / 'hotels.csv').read_bytes()).hexdigest()
    stays = client.post('/api/v1/travel/search/advanced',json={'city':'Bangkok'}).json()
    assert stays['source'] == source
    assert all(h['data_kind']=='sample' and h['availability']=='not_checked' and h['bookable'] is False for h in stays['hotels'])
    live = client.get('/api/v1/travel/live/status')
    assert live.status_code == 503
    assert live.json()['source'] is None and 'hotels' not in live.json()


def test_public_country_list_comes_from_the_rows_the_search_serves():
    data = client.get('/api/v1/travel/locations/countries').json()
    assert data['status'] == 'success'
    assert data['countries'] == sorted(data['countries'])
    assert data['count'] == len(data['countries'])
    assert 'Japan' in data['countries'] and 'Thailand' in data['countries']
    assert len(data['countries']) == 33  # the 68 cities fall inside 33 countries
    japan = client.post('/api/v1/travel/search/advanced', json={'country': 'Japan', 'city': 'Kyoto'}).json()
    assert japan['hotels'] and all(hotel['country'] == 'Japan' for hotel in japan['hotels'])


def test_documented_catalog_routes_answer_on_the_public_function():
    """The three routes that answered 404 on the deployment.

    Each was documented, had inventory behind it, and returned 404 from the public function
    because the adapter never served it. They answer from the sample rows and say so.
    """
    hotels = client.get('/api/v1/travel/recommendations/India/Goa').json()
    assert hotels['status'] == 'success' and hotels['hotels']
    assert all(h['data_kind'] == 'sample' and h['availability'] == 'not_checked' for h in hotels['hotels'])

    area = client.get('/api/v1/travel/area/India/Goa/Candolim').json()
    assert area['status'] == 'success' and area['hotels']
    assert area['safety_info']['safety_score']

    names = [h['hotel_name'] for h in hotels['hotels'][:2]]
    query = '&'.join('hotel_ids=' + name.replace(' ', '%20') for name in names)
    comparison = client.get('/api/v1/travel/hotels/comparison?' + query).json()
    assert comparison['status'] == 'success'
    assert comparison['comparison_metrics']['price_range'].startswith('$')
    assert all(row['bookable'] is False for row in comparison['comparison'])
