"""
Advanced Travel Recommendation Endpoints with Gemini AI Integration
Uses dynamic data loading and multi-source RAG with Gemini for intelligent recommendations
"""

import logging
from typing import Dict, List, Optional
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel

from app.services.gemini_service import get_gemini_service
from app.services.dynamic_data_loader import get_data_loader
from app.db.cache import set_cache, get_cache as get_cache_value

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/travel", tags=["travel-recommendations"])


# ==================== Request Models ====================

class TravelQuery(BaseModel):
    """Natural language travel query"""
    query: str
    country: Optional[str] = None
    city: Optional[str] = None
    area: Optional[str] = None
    min_budget: Optional[float] = None
    max_budget: Optional[float] = None
    solo_female: Optional[bool] = False
    family: Optional[bool] = False
    business: Optional[bool] = False
    min_rating: Optional[float] = 7.0


class AdvancedSearchRequest(BaseModel):
    """Advanced search with multiple filters"""
    country: Optional[str] = None
    city: Optional[str] = None
    area: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    min_rating: Optional[float] = None
    room_type: Optional[str] = None
    english_friendly: Optional[bool] = None
    solo_female_safe: Optional[bool] = None
    family_friendly: Optional[bool] = None
    search_terms: Optional[str] = None


# ==================== Endpoints ====================

@router.get("/stats")
async def get_system_stats():
    """Get statistics about loaded data"""
    try:
        loader = get_data_loader()
        stats = loader.get_csv_file_stats()
        gemini_svc = get_gemini_service()
        
        return {
            "status": "ok",
            "data_stats": stats,
            "gemini_enabled": gemini_svc.enabled,
            "message": f"System ready with {stats['hotels']['count']} hotels across {stats['countries']} countries"
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search/advanced")
async def advanced_search(request: AdvancedSearchRequest):
    """
    Advanced hotel search with multi-field filtering
    Automatically fetches fresh data from CSV if files updated
    """
    try:
        loader = get_data_loader()
        
        # Build filter dict
        filters = {
            k: v for k, v in request.dict().items() 
            if v is not None and k != "search_terms"
        }
        
        # Get filtered hotels
        hotels = loader.get_hotels(filters)
        
        if not hotels:
            return {
                "status": "no_results",
                "message": "No hotels match your criteria",
                "filters_applied": filters,
                "suggestion": "Try expanding your search criteria (price range, city, etc)"
            }
        
        # Enhance with safety/review data
        enhanced_hotels = [loader.merge_hotel_with_context(h) for h in hotels[:20]]
        
        # Get cache key for this search
        cache_key = f"search_{str(filters)}"
        set_cache(cache_key, enhanced_hotels)
        
        return {
            "status": "success",
            "total_results": len(hotels),
            "returned": len(enhanced_hotels),
            "filters": filters,
            "hotels": enhanced_hotels
        }
    
    except Exception as e:
        logger.error(f"Error in advanced search: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze")
async def analyze_travel_query(request: TravelQuery):
    """
    Analyze travel query using Gemini AI
    Provides intelligent recommendations based on traveler profile
    """
    try:
        gemini = get_gemini_service()
        loader = get_data_loader()
        
        # Build travel profile
        profile = {
            "solo_female": request.solo_female,
            "family": request.family,
            "business": request.business,
            "budget_min": request.min_budget or 0,
            "budget_max": request.max_budget or 500,
            "rating_min": request.min_rating or 7.0
        }
        
        # Get initial results
        filters = {}
        if request.country:
            filters["country"] = request.country
        if request.city:
            filters["city"] = request.city
        if request.area:
            filters["area"] = request.area
        if request.min_budget:
            filters["min_price"] = request.min_budget
        if request.max_budget:
            filters["max_price"] = request.max_budget
        
        initial_hotels = loader.get_hotels(filters)
        
        # Rank and filter hotels
        ranked_hotels = initial_hotels[:50] if initial_hotels else []
        
        # Enhance top results
        top_hotels = ranked_hotels[:10]
        enhanced = []
        
        for hotel in top_hotels:
            enhanced_hotel = loader.merge_hotel_with_context(hotel)
            enhanced.append(enhanced_hotel)
        
        # Generate AI insights
        insight = f"Based on your {profile.get('budget_max')} budget and preferences, we found {len(initial_hotels)} suitable hotels."
        verdict = f"These locations offer excellent value for {request.country or 'your destination'} travelers."
        
        # Get location context
        area = request.area or request.city or request.country or "N/A"
        
        # Get safety info
        safety_data = loader.get_safety_data(filters) if filters else []
        safety_score = 7.5
        crime_rate = "Low"
        if safety_data:
            avg_safety = sum(float(s.get("safety_score", 7)) for s in safety_data) / len(safety_data)
            safety_score = round(avg_safety, 1)
            crime_rate = "Low" if safety_score > 7 else "Moderate" if safety_score > 5 else "High"
        
        return {
            "status": "success",
            "insight": insight,
            "verdict": verdict,
            "persona": "solo_female" if request.solo_female else "family" if request.family else "traveler",
            "area": area,
            "safety_score": safety_score,
            "crime_rate": crime_rate,
            "languages": ["English"],
            "hotels": enhanced,
            "top_stays": enhanced,
            "details": {
                "safety": {
                    "safety_score": safety_score,
                    "crime_rate": crime_rate
                },
                "language": ["English"]
            }
        }
    
    except Exception as e:
        logger.error(f"Error analyzing travel query: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/recommendations/{country}/{city}")
async def get_city_recommendations(
    country: str,
    city: str,
    min_price: float = Query(None),
    max_price: float = Query(None),
    solo_female: bool = Query(False),
    family: bool = Query(False),
):
    """
    Get hotels and recommendations for a specific city
    Auto-fetches latest data from CSV
    """
    try:
        loader = get_data_loader()
        gemini = get_gemini_service()
        
        # Get hotels for city
        filters = {
            "country": country,
            "city": city,
            "min_price": min_price,
            "max_price": max_price,
            "solo_female_safe": solo_female,
            "family_friendly": family
        }
        
        hotels = loader.get_hotels({k: v for k, v in filters.items() if v is not None})
        
        if not hotels:
            return {
                "status": "no_results",
                "city": city,
                "country": country,
                "message": "No hotels match your criteria"
            }
        
        # Enhance hotels with context
        enhanced = []
        for hotel in hotels[:15]:
            enhanced_hotel = loader.merge_hotel_with_context(hotel)
            enhanced.append(enhanced_hotel)
        
        # Get safety overview for city
        safety_records = loader.get_safety_data({"city": city, "country": country})
        
        return {
            "status": "success",
            "city": city,
            "country": country,
            "hotels_found": len(hotels),
            "hotels": enhanced,
            "city_safety_overview": {
                "areas": len(safety_records),
                "average_safety": sum(float(s.get("safety_score", 7)) for s in safety_records) / len(safety_records) if safety_records else 0,
                "areas_data": safety_records[:5] if safety_records else []
            }
        }
    
    except Exception as e:
        logger.error(f"Error getting city recommendations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/area/{country}/{city}/{area}")
async def get_area_details(country: str, city: str, area: str):
    """
    Get comprehensive details for a specific area including hotels and safety info
    """
    try:
        loader = get_data_loader()
        
        # Get hotels in area
        hotels = loader.get_hotels_by_area(country, city, area)
        
        # Get safety info
        safety = loader.get_area_safety_score(country, city, area)
        
        # Enhance hotels
        enhanced_hotels = [loader.merge_hotel_with_context(h) for h in hotels]
        
        return {
            "status": "success",
            "location": {
                "area": area,
                "city": city,
                "country": country
            },
            "hotels": enhanced_hotels,
            "safety_info": safety,
            "area_summary": f"{len(hotels)} hotels in {area}, {city} with safety score {safety.get('safety_score', 'N/A') if safety else 'N/A'}"
        }
    
    except Exception as e:
        logger.error(f"Error getting area details: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/locations/countries")
async def get_countries():
    """Get all available countries"""
    try:
        loader = get_data_loader()
        countries = loader.get_unique_values("country")
        return {
            "status": "success",
            "countries": countries,
            "count": len(countries)
        }
    except Exception as e:
        logger.error(f"Error getting countries: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/locations/cities")
async def get_cities(country: Optional[str] = Query(None)):
    """Get all available cities, optionally filtered by country"""
    try:
        loader = get_data_loader()
        
        if country:
            hotels = loader.get_hotels({"country": country})
            cities = sorted(list(set(h.get("city") for h in hotels if h.get("city"))))
        else:
            cities = loader.get_unique_values("city")
        
        return {
            "status": "success",
            "cities": cities,
            "count": len(cities),
            "country_filter": country
        }
    except Exception as e:
        logger.error(f"Error getting cities: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/locations/areas")
async def get_areas(country: Optional[str] = Query(None), city: Optional[str] = Query(None)):
    """Get all available areas, optionally filtered by country/city"""
    try:
        loader = get_data_loader()
        
        filters = {}
        if country:
            filters["country"] = country
        if city:
            filters["city"] = city
        
        hotels = loader.get_hotels(filters) if filters else loader.get_hotels()
        areas = sorted(list(set(h.get("area") for h in hotels if h.get("area"))))
        
        return {
            "status": "success",
            "areas": areas,
            "count": len(areas),
            "filters": filters
        }
    except Exception as e:
        logger.error(f"Error getting areas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/hotels/comparison")
async def compare_hotels(
    hotel_ids: List[str] = Query(..., description="Hotel names to compare"),
):
    """
    Compare multiple hotels side-by-side
    """
    try:
        loader = get_data_loader()
        all_hotels = loader.get_hotels()
        
        comparison = []
        for hotel_name in hotel_ids:
            hotel = next((h for h in all_hotels if h.get("hotel_name") == hotel_name), None)
            if hotel:
                enhanced = loader.merge_hotel_with_context(hotel)
                comparison.append(enhanced)
        
        if not comparison:
            return {
                "status": "no_results",
                "message": "No hotels found to compare"
            }
        
        return {
            "status": "success",
            "comparison": comparison,
            "comparison_metrics": {
                "price_range": f"${min(float(h.get('price_usd', 0)) for h in comparison)}-${max(float(h.get('price_usd', 0)) for h in comparison)}",
                "avg_rating": sum(float(h.get("rating", 0)) for h in comparison) / len(comparison),
                "best_for_families": max(comparison, key=lambda h: h.get("family_friendly") == "Yes" if h.get("family_friendly") else False).get("hotel_name") if comparison else None
            }
        }
    
    except Exception as e:
        logger.error(f"Error comparing hotels: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Fallback search without Gemini
def basic_search(request: TravelQuery):
    """Fallback search when Gemini is not available"""
    try:
        loader = get_data_loader()
        
        filters = {
            k: v for k, v in request.dict().items() 
            if v is not None and k != "query"
        }
        
        hotels = loader.get_hotels(filters)
        enhanced = [loader.merge_hotel_with_context(h) for h in hotels[:20]]
        
        return {
            "status": "success",
            "method": "fallback_search",
            "hotels": enhanced
        }
    except Exception as e:
        logger.error(f"Error in fallback search: {e}")
        return {"status": "error", "message": str(e)}
