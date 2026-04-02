#!/usr/bin/env python
"""
Test script for POST /api/v1/travel/analyze endpoint
Run this from the backend directory after starting the server
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8000"
LOGS_DIR = Path(__file__).parent / "logs"
TEST_LOG = LOGS_DIR / "test_results.log"

LOGS_DIR.mkdir(exist_ok=True)

# Test cases
test_cases = [
    {
        "name": "Basic query with location",
        "payload": {
            "query": "safe stay for family near MG Road",
            "location": "Bangalore"
        }
    },
    {
        "name": "Query without location",
        "payload": {
            "query": "budget hotels in Delhi",
            "location": None
        }
    },
    {
        "name": "Solo female traveler query",
        "payload": {
            "query": "safe stay for solo female in Mumbai",
            "location": "Mumbai"
        }
    },
    {
        "name": "Luxury stay query",
        "payload": {
            "query": "luxury hotels in Goa with beach access",
            "location": "Goa"
        }
    },
    {
        "name": "Empty query (should fail)",
        "payload": {
            "query": "",
            "location": "Bangalore"
        },
        "expect_error": True
    }
]

def log_result(message):
    """Log result to both console and file"""
    print(message)
    with open(TEST_LOG, "a", encoding="utf-8") as f:
        f.write(message + "\n")

def clear_log():
    """Clear previous test log"""
    if TEST_LOG.exists():
        TEST_LOG.unlink()

def run_tests():
    """Run all test cases"""
    clear_log()
    log_result("=" * 70)
    log_result("StaySense AI API Test Suite")
    log_result("=" * 70)
    log_result(f"Base URL: {BASE_URL}\n")

    passed = 0
    failed = 0

    for idx, test in enumerate(test_cases, 1):
        log_result(f"\n[Test {idx}] {test['name']}")
        log_result("-" * 70)

        payload = test["payload"]
        expect_error = test.get("expect_error", False)

        try:
            response = requests.post(
                f"{BASE_URL}/api/v1/travel/analyze",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )

            log_result(f"Status Code: {response.status_code}")

            if expect_error:
                if response.status_code >= 400:
                    log_result("✓ PASS: Expected error received")
                    passed += 1
                else:
                    log_result("✗ FAIL: Expected error but got success")
                    failed += 1
            else:
                if response.status_code == 200:
                    data = response.json()
                    log_result("✓ PASS: Request successful")
                    log_result(f"Response Structure:")
                    log_result(f"  - source: {data.get('source')}")
                    log_result(f"  - area: {data['data'].get('area')}")
                    log_result(f"  - persona: {data['data'].get('persona')}")
                    log_result(f"  - top_stays: {len(data['data'].get('top_stays', []))} hotels")
                    log_result(f"  - insight_available: {'Yes' if data['data'].get('insight') else 'No'}")
                    passed += 1
                else:
                    log_result(f"✗ FAIL: Got status {response.status_code}")
                    try:
                        log_result(f"Error: {response.json()}")
                    except:
                        log_result(f"Response: {response.text}")
                    failed += 1

        except requests.exceptions.ConnectionError:
            log_result("✗ FAIL: Cannot connect to server")
            log_result("   Make sure backend is running: python -m uvicorn app.main:app --reload")
            failed += 1
        except Exception as e:
            log_result(f"✗ FAIL: {str(e)}")
            failed += 1

    # Summary
    log_result("\n" + "=" * 70)
    log_result("Test Summary")
    log_result("=" * 70)
    log_result(f"Passed: {passed}/{len(test_cases)}")
    log_result(f"Failed: {failed}/{len(test_cases)}")
    log_result(f"Test log saved to: {TEST_LOG}")
    log_result("=" * 70)

    return failed == 0

if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)
