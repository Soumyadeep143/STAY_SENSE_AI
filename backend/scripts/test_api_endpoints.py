import requests
import json
import sys

BASE_URL = "http://127.0.0.1:8000"

def print_result(method, endpoint, res):
    print(f"\n[{method}] {endpoint}")
    print(f"Status Code: {res.status_code}")
    try:
        data = res.json()
        formatted = json.dumps(data, indent=2)
        if len(formatted) > 500:
            print(formatted[:500] + "\n... [Response truncated for readability]")
        else:
            print(formatted)
    except Exception:
        print(res.text[:500])
    
    if res.status_code >= 400:
        print("❌ TEST FAILED")
    else:
        print("✅ TEST PASSED")
    print("-" * 60)

def run_tests():
    print("=" * 60)
    print("🚀 STAYSENSE AI - FULL API ENDPOINT TEST SUITE")
    print("=" * 60)

    endpoints_to_test = [
        # 1. Core Endpoints
        ("GET", "/", None, None),
        ("GET", "/health", None, None),
        
        # 2. LangChain Agents
        ("GET", "/api/v1/agents/status", None, None),
        
        # Using realistic data from CSV context (Bangkok, Thailand - solo female)
        ("POST", "/api/v1/agents/query", {"query": "Safe hotel in Bangkok for solo female with good English", "persona": "solo_female", "use_behavior": True}, None),
        
        ("POST", "/api/v1/agents/planner/analyze", None, {
            "query": "Family-friendly hotel Bali with safety considerations",
            "persona": "family",
            "budget": "medium",
            "country": "Indonesia",
            "city": "Bali"
        }),
        
        # Real hotel from context: "The Landmark" in Bangkok
        ("POST", "/api/v1/agents/behavior/analyze", None, {
            "location": "Bangkok",
            "hotel": "The Landmark",
            "persona": "solo_female"
        }),
        
        ("POST", "/api/v1/agents/recommendations/advanced", None, {
            "query": "safe stay for family near MG Road",
            "persona": "family",
            "budget": "medium",
            "priority_safety": True,
            "city": "Bangalore",
            "country": "India"
        }),

        # 3. Dynamic Data / Travel API
        ("GET", "/api/v1/travel/stats", None, None),
        ("GET", "/api/v1/travel/locations/countries", None, None),
        ("GET", "/api/v1/travel/locations/cities", None, None),
        ("GET", "/api/v1/travel/locations/areas", None, None),
        
        ("POST", "/api/v1/travel/analyze", None, {
            "query": "safe stay for family near MG Road",
            "parameters": {
                "city": "Bangalore",
                "travel_type": "family",
                "safety_priority": 9
            }
        }),
        ("POST", "/api/v1/travel/search/advanced", None, {
            "country": "Thailand",
            "city": "Bangkok",
            "budget": "medium",
            "traveler_type": "solo_female"
        }),
        
        ("GET", "/api/v1/travel/recommendations/Thailand/Bangkok", None, None),
        ("GET", "/api/v1/travel/area/Thailand/Bangkok/Silom", None, None),
        ("GET", "/api/v1/travel/hotels/comparison", {"hotel_ids": "1,2,3"}, None)
    ]

    passed = 0
    for method, url, params, json_data in endpoints_to_test:
        full_url = f"{BASE_URL}{url}"
        try:
            if method == "GET":
                res = requests.get(full_url, params=params)
            elif method == "POST":
                res = requests.post(full_url, params=params, json=json_data)
            
            print_result(method, url, res)
            if res.status_code < 400:
                passed += 1
        except Exception as e:
            print(f"\n[{method}] {url}")
            print(f"❌ TEST FAILED with Exception: {e}")
            print("-" * 60)

    print(f"\n🎉 RESULTS: {passed}/{len(endpoints_to_test)} TESTS PASSED")
    if passed != len(endpoints_to_test):
        print("⚠️ Some tests failed. Check the logs above.")

if __name__ == "__main__":
    try:
        # Check if server is up before running tests
        requests.get(f"{BASE_URL}/health")
        run_tests()
    except requests.exceptions.ConnectionError:
        print(f"\n❌ Error: Could not connect to {BASE_URL}.")
        print("Make sure the FastAPI backend server is running first.")
        print("Start it using 'python main.py' in the backend directory.")
        sys.exit(1)