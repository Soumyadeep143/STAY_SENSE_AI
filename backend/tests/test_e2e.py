"""
End-to-End Tests for StaySense AI
Tests the complete pipeline: Frontend → Backend → Agents → Vector DB
"""
import pytest
import asyncio
import json
from typing import Dict, Any

# Test configurations
TEST_QUERIES = [
    {
        "query": "Safe hotel for solo female traveler in Bangkok near metro",
        "parameters": {
            "city": "Bangkok",
            "country": "Thailand",
            "travel_type": "solo_female",
            "budget": "medium",
            "safety_priority": 8,
            "behavior_analysis": True
        }
    },
    {
        "query": "Family-friendly hotel in Paris with good English speaking staff",
        "parameters": {
            "city": "Paris",
            "country": "France",
            "travel_type": "family",
            "budget": "luxury",
            "safety_priority": 7,
            "behavior_analysis": True
        }
    },
    {
        "query": "Budget backpacker hostel in Mexico City with social atmosphere",
        "parameters": {
            "city": "Mexico City",
            "country": "Mexico",
            "travel_type": "backpacker",
            "budget": "budget",
            "safety_priority": 6,
            "behavior_analysis": True
        }
    },
]

# ============================================================================
# Vector DB Tests
# ============================================================================

def test_vector_db_initialization():
    """Test FAISS vector DB initialization"""
    from app.rag.retriever import RAGRetriever
    
    try:
        retriever = RAGRetriever()
        assert retriever.index is not None
        print("✅ Vector DB initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Vector DB initialization failed: {e}")
        return False


def test_vector_search():
    """Test vector semantic search"""
    from app.rag.retriever import RAGRetriever
    
    try:
        retriever = RAGRetriever()
        results = retriever.search("safe hotel Bangkok", limit=5)
        
        assert len(results) > 0
        assert all("hotel" in r or "name" in r.lower() for r in results)
        print(f"✅ Vector search returned {len(results)} results")
        return True
    except Exception as e:
        print(f"❌ Vector search failed: {e}")
        return False


def test_vector_filtering():
    """Test vector search with filters"""
    from app.rag.retriever import RAGRetriever
    
    try:
        retriever = RAGRetriever()
        
        # Search with price filter
        results = retriever.search(
            "hotel",
            limit=10,
            filters={"price_range": (50, 150)}
        )
        
        assert len(results) > 0
        print(f"✅ Filtered search returned {len(results)} results")
        return True
    except Exception as e:
        print(f"❌ Filtered search failed: {e}")
        return False


# ============================================================================
# Agent Tests
# ============================================================================

def test_planner_agent():
    """Test planner agent"""
    from app.agents.planner_agent import PlannerAgent
    from app.rag.retriever import RAGRetriever
    
    try:
        retriever = RAGRetriever()
        planner = PlannerAgent(retriever)
        
        analysis = planner.analyze(
            query="Safe hotel in Bangkok",
            travel_type="solo_female"
        )
        
        assert analysis is not None
        assert "insight" in analysis or "analysis" in str(analysis).lower()
        print("✅ Planner agent analysis successful")
        return True
    except Exception as e:
        print(f"❌ Planner agent failed: {e}")
        return False


def test_behavior_agent():
    """Test behavior agent"""
    from app.agents.behavior_agent import BehaviorAgent
    
    try:
        behavior = BehaviorAgent()
        
        analysis = behavior.analyze(
            location="Bangkok",
            travel_type="solo_female",
            hotels_data=[]
        )
        
        assert analysis is not None
        print("✅ Behavior agent analysis successful")
        return True
    except Exception as e:
        print(f"❌ Behavior agent failed: {e}")
        return False


def test_crew_integration():
    """Test full crew integration"""
    from app.agents.travel_crew import TravelAnalysisCrew
    from app.rag.retriever import RAGRetriever
    
    try:
        retriever = RAGRetriever()
        crew = TravelAnalysisCrew(rag_retriever=retriever)
        
        result = crew.analyze_travel_query(
            query="Safe hotel in Bangkok",
            parameters={
                "city": "Bangkok",
                "travel_type": "solo_female",
                "safety_priority": 8
            }
        )
        
        assert result is not None
        assert "hotels" in result or "recommendations" in str(result).lower()
        print("✅ Crew integrationtest successful")
        return True
    except Exception as e:
        print(f"❌ Crew integration failed: {e}")
        return False


# ============================================================================
# API Endpoint Tests
# ============================================================================

@pytest.mark.asyncio
async def test_analyze_endpoint():
    """Test /analyze endpoint"""
    from fastapi.testclient import TestClient
    from app.main import app
    
    try:
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/travel/analyze",
            json={
                "query": "Safe hotel in Bangkok",
                "parameters": {
                    "city": "Bangkok",
                    "travel_type": "solo_female",
                    "safety_priority": 8
                }
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        print("✅ Analyze endpoint test passed")
        return True
    except Exception as e:
        print(f"❌ Analyze endpoint failed: {e}")
        return False


@pytest.mark.asyncio
async def test_search_hotels_endpoint():
    """Test /search-hotels endpoint"""
    from fastapi.testclient import TestClient
    from app.main import app
    
    try:
        client = TestClient(app)
        
        response = client.post(
            "/api/v1/travel/search-hotels",
            json={
                "query": "safe hotel bangkok",
                "limit": 10
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        print(f"✅ Search hotels endpoint returned {len(data.get('results', []))} results")
        return True
    except Exception as e:
        print(f"❌ Search hotels endpoint failed: {e}")
        return False


@pytest.mark.asyncio
async def test_get_hotels_endpoint():
    """Test /hotels endpoint with filters"""
    from fastapi.testclient import TestClient
    from app.main import app
    
    try:
        client = TestClient(app)
        
        response = client.get(
            "/api/v1/travel/hotels",
            params={
                "city": "Bangkok",
                "min_price": 30,
                "max_price": 200,
                "limit": 10
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "hotels" in data
        print(f"✅ Get hotels endpoint returned {len(data.get('hotels', []))} hotels")
        return True
    except Exception as e:
        print(f"❌ Get hotels endpoint failed: {e}")
        return False


@pytest.mark.asyncio
async def test_safety_endpoint():
    """Test /safety endpoint"""
    from fastapi.testclient import TestClient
    from app.main import app
    
    try:
        client = TestClient(app)
        
        response = client.get(
            "/api/v1/travel/safety",
            params={
                "city": "Bangkok",
                "area": "Silom"
            }
        )
        
        assert response.status_code == 200
        print("✅ Safety endpoint test passed")
        return True
    except Exception as e:
        print(f"❌ Safety endpoint failed: {e}")
        return False


@pytest.mark.asyncio
async def test_health_endpoint():
    """Test /health endpoint"""
    from fastapi.testclient import TestClient
    from app.main import app
    
    try:
        client = TestClient(app)
        
        response = client.get("/api/v1/travel/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") in ["healthy", "degraded"]
        print("✅ Health endpoint test passed")
        return True
    except Exception as e:
        print(f"❌ Health endpoint failed: {e}")
        return False


# ============================================================================
# Integration Tests
# ============================================================================

def test_complete_pipeline():
    """Test complete pipeline from query to recommendations"""
    from app.agents.travel_crew import TravelAnalysisCrew
    from app.rag.retriever import RAGRetriever
    
    try:
        print("\n🔄 Testing complete pipeline...")
        
        retriever = RAGRetriever()
        crew = TravelAnalysisCrew(rag_retriever=retriever)
        
        results = []
        for test_case in TEST_QUERIES:
            print(f"\n📍 Testing: {test_case['query']}")
            
            result = crew.analyze_travel_query(
                query=test_case["query"],
                parameters=test_case["parameters"]
            )
            
            assert result is not None
            assert "hotels" in result or "recommendations" in str(result).lower()
            
            results.append({
                "query": test_case["query"],
                "status": "✅ passed",
                "hotels_found": len(result.get("hotels", []))
            })
        
        print("\n" + "="*60)
        print("PIPELINE TEST RESULTS")
        print("="*60)
        for r in results:
            print(f"{r['status']} | {r['query'][:50]}... ({r['hotels_found']} hotels)")
        
        return all(r["status"] == "✅ passed" for r in results)
    except Exception as e:
        print(f"❌ Complete pipeline failed: {e}")
        return False


# ============================================================================
# Main Test Runner
# ============================================================================

def run_all_tests():
    """Run all tests and generate report"""
    print("\n" + "="*70)
    print("🧪 STAYSTAY AI - COMPLETE TEST SUITE")
    print("="*70)
    
    test_results = {}
    
    # Vector DB Tests
    print("\n📦 VECTOR DATABASE TESTS")
    print("-" * 70)
    test_results["Vector DB Init"] = test_vector_db_initialization()
    test_results["Vector Search"] = test_vector_search()
    test_results["Vector Filtering"] = test_vector_filtering()
    
    # Agent Tests
    print("\n🤖 AGENT TESTS")
    print("-" * 70)
    test_results["Planner Agent"] = test_planner_agent()
    test_results["Behavior Agent"] = test_behavior_agent()
    test_results["Crew Integration"] = test_crew_integration()
    
    # API Tests (Note: requires running server)
    print("\n🌐 API ENDPOINT TESTS")
    print("-" * 70)
    try:
        import asyncio
        loop = asyncio.get_event_loop()
        test_results["Analyze Endpoint"] = loop.run_until_complete(test_analyze_endpoint())
        test_results["Search Hotels Endpoint"] = loop.run_until_complete(test_search_hotels_endpoint())
        test_results["Get Hotels Endpoint"] = loop.run_until_complete(test_get_hotels_endpoint())
        test_results["Safety Endpoint"] = loop.run_until_complete(test_safety_endpoint())
        test_results["Health Endpoint"] = loop.run_until_complete(test_health_endpoint())
    except Exception as e:
        print(f"⚠️  Skipping API tests (requires running server): {e}")
    
    # Integration Tests
    print("\n🔗 INTEGRATION TESTS")
    print("-" * 70)
    test_results["Complete Pipeline"] = test_complete_pipeline()
    
    # Summary
    print("\n" + "="*70)
    print("📊 TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for v in test_results.values() if v)
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status:10} | {test_name}")
    
    print("-" * 70)
    print(f"Result: {passed}/{total} tests passed ({passed*100//total}%)")
    print("="*70 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
