"""Assert the local travel workflows against real sample CSV and MiniLM/FAISS.

The archived harness tested obsolete method and route contracts, then caught
AssertionError and returned False, which pytest treated as passing. Keep all
historical named scenarios, and make failures actual failed assertions.
Gemini success requires a credentialed integration run and is not simulated.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agents.behavior_agent import BehaviorAgent
from app.agents.planner_agent import PlannerAgent
from app.api.v1.advanced_endpoints import advanced_router, get_rag_retriever
from app.core.config import settings
from app.main import app
from app.rag.retriever import RAGRetriever


@pytest.fixture(scope='module')
def retriever():
    return RAGRetriever()


@pytest.fixture(scope='module')
def local_rag(retriever):
    local = FastAPI()
    local.include_router(advanced_router, prefix='/api/v1')
    local.dependency_overrides[get_rag_retriever] = lambda: retriever
    return TestClient(local)


def test_vector_db_initialization(retriever):
    assert retriever.index.ntotal == 248
    assert retriever.index.d == 384


def test_vector_search(retriever):
    results = retriever.search('Riverside Retreat Bangkok', limit=5)
    assert len(results) == 5
    assert any(r['hotel_name'] == 'Riverside Retreat' and r['city'] == 'Bangkok' for r in results)
    assert all(r['data_kind'] == 'sample' and r['bookable'] is False for r in results)


def test_vector_filtering(retriever):
    results = retriever.search('hotel', limit=10, filters={'price_range': (50, 150)})
    assert len(results) == 10
    assert all(50 <= r['price_per_night'] <= 150 for r in results)


def test_planner_agent():
    plan = PlannerAgent().create_plan({'persona':'solo_female','priority':['safety'],'location':'Bangkok'})
    assert plan['safety'] and plan['female_traveler_safety'] and plan['multi_source_fusion']
    assert plan['location_filter'] == 'Bangkok'


def test_behavior_agent():
    result = BehaviorAgent().analyze_location_behavior('Bangkok')
    assert result['location'] == 'Bangkok'
    assert result['analysis']['insights'] == []
    assert result['analysis']['social_atmosphere'] is None  # no behavior inference without evidence


def test_crew_integration(local_rag, monkeypatch):
    monkeypatch.setattr(settings, 'GEMINI_API_KEY', '')
    response = local_rag.post('/api/v1/travel/recommendations',json={'query':'Safe hotel in Bangkok','parameters':{'city':'Bangkok','travel_type':'solo_female','safety_priority':8}})
    assert response.status_code == 503
    assert response.json()['detail'] == 'Gemini travel analysis is not configured.'


def test_analyze_endpoint():
    response = TestClient(app).post('/api/v1/travel/analyze',json={'query':'Stay in Bangkok','city':'Bangkok','country':'Thailand'})
    assert response.status_code == 200
    assert response.json()['area'] == 'Bangkok'
    assert response.json()['hotels']
    assert all(r['city'] == 'Bangkok' for r in response.json()['hotels'])


def test_search_hotels_endpoint(local_rag):
    response = local_rag.post('/api/v1/travel/search-hotels',json={'query':'Bangkok hostel','limit':2,'filters':{'city':'Bangkok'}})
    assert response.status_code == 200
    result = response.json()
    assert result['count'] == 2 and result['index'] == 'FAISS'
    assert all(r['city'] == 'Bangkok' and not r['bookable'] for r in result['results'])


def test_get_hotels_endpoint(local_rag):
    response = local_rag.get('/api/v1/travel/hotels',params={'city':'Bangkok','min_price':30,'max_price':200,'limit':10})
    assert response.status_code == 200
    stays = response.json()['hotels']
    assert stays and all(r['city'] == 'Bangkok' and 30 <= r['price_per_night'] <= 200 for r in stays)


def test_safety_endpoint(local_rag):
    response = local_rag.get('/api/v1/travel/safety',params={'city':'Bangkok','area':'Silom'})
    assert response.status_code == 200
    assert response.json()['verified_safety_guidance'] is False
    assert all(row['city'] == 'Bangkok' and row['area'] == 'Silom' for row in response.json()['safety_data'])


def test_health_endpoint(local_rag):
    response = local_rag.get('/api/v1/travel/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'healthy' and response.json()['documents_indexed'] is True


def test_complete_pipeline(local_rag):
    for city, query in [
        ('Bangkok','Safe hotel for solo female traveler in Bangkok near metro'),
        ('Paris','Family-friendly hotel in Paris with good English speaking staff'),
        ('Mexico City','Budget backpacker hostel in Mexico City with social atmosphere'),
    ]:
        response = local_rag.post('/api/v1/travel/search-hotels',json={'query':query,'filters':{'city':city},'limit':3})
        assert response.status_code == 200
        rows = response.json()['results']
        assert rows and all(r['city'] == city and r['data_kind'] == 'sample' and not r['bookable'] for r in rows)
