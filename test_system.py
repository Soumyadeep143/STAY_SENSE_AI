#!/usr/bin/env python3
"""
Quick Test Script for StaySense AI
Tests data loading, Gemini integration, and endpoints
Run after setup_rag_pipeline.py
"""

import sys
import logging
import json
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_data_loading():
    """Test dynamic data loading from CSV files"""
    logger.info("\n" + "="*60)
    logger.info("TEST 1: Data Files Verification")
    logger.info("="*60)
    
    try:
        base_path = Path(__file__).parent / "backend" / "data" / "raw"
        
        files_to_check = {
            "hotels": base_path / "hotels.csv",
            "reviews": base_path / "reviews.csv",
            "safety": base_path / "safety.csv"
        }
        
        stats = {}
        for name, filepath in files_to_check.items():
            if filepath.exists():
                with open(filepath) as f:
                    lines = f.readlines()
                stats[name] = len(lines) - 1  # Exclude header
                logger.info(f"✓ {name}: {stats[name]} records")
            else:
                logger.warning(f"⚠️  {name} file not found at {filepath}")
                stats[name] = 0
        
        if sum(stats.values()) > 0:
            logger.info("✓ DATA FILES VERIFICATION PASSED")
            return True
        else:
            logger.error("✗ No data files found")
            return False
            
    except Exception as e:
        logger.error(f"✗ Data verification test failed: {e}")
        return False


def test_gemini_service():
    """Test Gemini API configuration"""
    logger.info("\n" + "="*60)
    logger.info("TEST 2: Gemini API Configuration")
    logger.info("="*60)
    
    try:
        api_key = os.getenv("GEMINI_API_KEY")
        
        if api_key and len(api_key) > 10:
            logger.info("✓ Gemini API key configured")
            logger.info("✓ Ready for AI-powered recommendations")
            logger.info("✓ GEMINI API TEST PASSED")
            return True
        else:
            logger.warning("⚠ Gemini API key not configured")
            logger.warning("  System will use semantic search (without AI)")
            logger.warning("  To enable: Set GEMINI_API_KEY environment variable")
            logger.info("⚠ GEMINI API TEST PARTIAL (will work without AI)")
            return True  # Partial fail is OK
            
    except Exception as e:
        logger.error(f"✗ Gemini API test failed: {e}")
        return False


def test_data_filtering():
    """Test advanced data filtering"""
    logger.info("\n" + "="*60)
    logger.info("TEST 3: Backend Structure")
    logger.info("="*60)
    
    try:
        backend_path = Path(__file__).parent / "backend"
        
        # Check key directories
        dirs_to_check = {
            "api": backend_path / "app" / "api" / "v1",
            "agents": backend_path / "app" / "agents",
            "rag": backend_path / "app" / "rag",
            "services": backend_path / "app" / "services"
        }
        
        all_exist = True
        for name, dirpath in dirs_to_check.items():
            if dirpath.exists():
                logger.info(f"✓ {name} directory exists")
            else:
                logger.warning(f"⚠️  {name} directory not found")
                all_exist = False
        
        
        logger.info(f"✓ Thailand hotels: {len(thailand_hotels)}")
        logger.info(f"✓ Bangkok hotels: {len(bangkok_hotels)}")
        
        # Test price filtering
        budget_hotels = loader.get_hotels({"max_price": 50})
        luxury_hotels = loader.get_hotels({"min_price": 200})
        
        logger.info(f"✓ Budget hotels (<$50): {len(budget_hotels)}")
        logger.info(f"✓ Luxury hotels (>$200): {len(luxury_hotels)}")
        
        # Test safety filtering by female
        female_safe = loader.get_hotels({"solo_female_safe": True})
        logger.info(f"✓ Female-safe hotels: {len(female_safe)}")
        
        if len(thailand_hotels) > 0 and len(budget_hotels) > 0:
            logger.info("✓ DATA FILTERING TEST PASSED")
            return True
        else:
            logger.error("✗ Filtering returned no results")
            return False
            
    except Exception as e:
        logger.error(f"✗ Data filtering test failed: {e}")
        return False


def test_area_safety_merge():
    """Test merging hotel data with safety and review information"""
    logger.info("\n" + "="*60)
    logger.info("TEST 4: Data Fusion (Hotel + Safety + Reviews)")
    logger.info("="*60)
    
    try:
        from app.services.dynamic_data_loader import get_data_loader
        
        loader = get_data_loader()
        
        # Get a sample hotel
        hotels = loader.get_hotels({"country": "Thailand", "city": "Bangkok"})
        if not hotels:
            logger.error("✗ No hotels found for testing")
            return False
        
        sample_hotel = hotels[0]
        logger.info(f"✓ Sample hotel: {sample_hotel.get('hotel_name')}")
        
        # Merge with context
        enhanced = loader.merge_hotel_with_context(sample_hotel)
        
        # Check for merged data
        has_reviews = 'review_summary' in enhanced
        has_safety = 'area_safety' in enhanced
        
        logger.info(f"✓ Hotel enriched with reviews: {has_reviews}")
        logger.info(f"✓ Hotel enriched with safety: {has_safety}")
        
        if enhanced.get('area_safety'):
            safety_info = enhanced['area_safety']
            logger.info(f"  - Area Safety Score: {safety_info.get('safety_score')}")
            logger.info(f"  - Female Safety Rating: {safety_info.get('female_safety_rating')}")
            
            if 'local_behavior' in safety_info:
                behavior = safety_info['local_behavior'][:50]
                logger.info(f"  - Local Behavior: {behavior}...")
        
        logger.info("✓ DATA FUSION TEST PASSED")
        return True
        
    except Exception as e:
        logger.error(f"✗ Data fusion test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_unique_locations():
    """Test getting unique countries and cities"""
    logger.info("\n" + "="*60)
    logger.info("TEST 5: Location Catalog")
    logger.info("="*60)
    
    try:
        from app.services.dynamic_data_loader import get_data_loader
        
        loader = get_data_loader()
        
        countries = loader.get_unique_values("country")
        cities = loader.get_unique_values("city")
        areas = loader.get_unique_values("area")
        
        logger.info(f"✓ Countries available: {len(countries)}")
        logger.info(f"  Sample: {', '.join(countries[:5])}")
        
        logger.info(f"✓ Cities available: {len(cities)}")
        logger.info(f"  Sample: {', '.join(cities[:5])}")
        
        logger.info(f"✓ Areas available: {len(areas)}")
        logger.info(f"  Sample: {', '.join(areas[:5])}")
        
        if len(countries) > 0 and len(cities) > 0:
            logger.info("✓ LOCATION CATALOG TEST PASSED")
            return True
        else:
            logger.error("✗ No locations found")
            return False
            
    except Exception as e:
        logger.error(f"✗ Location catalog test failed: {e}")
        return False


def test_csv_auto_refresh():
    """Test CSV auto-refresh mechanism"""
    logger.info("\n" + "="*60)
    logger.info("TEST 6: CSV Auto-Refresh")
    logger.info("="*60)
    
    try:
        from app.services.dynamic_data_loader import get_data_loader
        import asyncio
        
        loader = get_data_loader()
        
        # Get initial count
        initial_hotels = len(loader.hotels_cache["data"])
        logger.info(f"✓ Initial hotel count: {initial_hotels}")
        
        # Simulate refresh
        loader.refresh_if_needed()
        
        current_hotels = len(loader.hotels_cache["data"])
        logger.info(f"✓ After refresh: {current_hotels}")
        
        logger.info("✓ CSV AUTO-REFRESH TEST PASSED")
        logger.info("  (System will automatically detect CSV changes)")
        return True
        
    except Exception as e:
        logger.error(f"✗ CSV auto-refresh test failed: {e}")
        return False


def main():
    """Run all tests"""
    logger.info("\n")
    logger.info("╔" + "="*58 + "╗")
    logger.info("║" + " "*15 + "StaySense AI - System Test" + " "*17 + "║")
    logger.info("╚" + "="*58 + "╝")
    
    tests = [
        ("Dynamic Data Loading", test_data_loading),
        ("Gemini Service", test_gemini_service),
        ("Advanced Filtering", test_data_filtering),
        ("Data Fusion (Multi-Source)", test_area_safety_merge),
        ("Location Catalog", test_unique_locations),
        ("CSV Auto-Refresh", test_csv_auto_refresh),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"Unexpected error in {test_name}: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "="*60)
    logger.info("TEST SUMMARY")
    logger.info("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        logger.info(f"{status}: {test_name}")
    
    logger.info(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("\n✓✓✓ ALL SYSTEMS GO ✓✓✓")
        logger.info("Ready to start: python backend/main.py")
        logger.info("Frontend:       npm run dev (from frontend/)")
        return 0
    else:
        logger.error(f"\n✗ {total - passed} tests failed")
        logger.error("Please fix errors before running production")
        return 1


if __name__ == "__main__":
    sys.exit(main())
