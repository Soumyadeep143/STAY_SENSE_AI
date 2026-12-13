"""
Advanced Travel API Endpoints with Crew AI and Vector DB
Handles intelligent travel recommendations with multi-source RAG
"""
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from app.core.logger import get_logger
from app.api.v1.langchain_agents_endpoints import get_planner_agent, get_behavior_agent
from app.rag.retriever import RAGRetriever
from app.db.cache import get_cache, set_cache
from app.core.config import settings
from app.services.dynamic_data_loader import get_data_loader

logger = get_logger(__name__)

# Initialize router
advanced_router = APIRouter(prefix="/travel", tags=["travel-advanced"])

# Request/Response Models
class AnalyzeRequest(BaseModel):
    """Travel analysis request"""
    query: str = Field(..., description="Natural language travel query")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Search parameters")


class SearchRequest(BaseModel):
    """Vector search request"""
    query: str = Field(..., description="Search query")
    limit: int = Field(10, ge=1, le=50, description="Number of results")
    filters: Optional[Dict[str, Any]] = None


class HotelResponse(BaseModel):
    """Hotel response model"""
    hotel_id: str
    name: str
    city: str
    country: str
    price_per_night: float
    rating: float
    safe_for_families: bool
    safe_for_solo_female: bool
    english_spoken: bool


# Singleton instances
_rag_retriever: Optional[RAGRetriever] = None
def get_rag_retriever() -> RAGRetriever:
    global _rag_retriever
    if _rag_retriever is None:
        _rag_retriever = RAGRetriever()
    return _rag_retriever


def analyze_with_agents(request: AnalyzeRequest) -> dict:
    if not settings.GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail='Gemini travel analysis is not configured.')
    parameters = request.parameters
    persona = parameters.get('travel_type', 'solo')
    planner = get_planner_agent().analyze_intent(request.query, persona, parameters.get('budget', 'medium'))
    place = parameters.get('city') or parameters.get('country') or 'Not specified'
    behavior = get_behavior_agent().analyze_behavior(place, 'Not specified', persona)
    if any(part.get('status') != 'success' for part in (planner, behavior)):
        raise HTTPException(status_code=502, detail='Travel analysis provider unavailable.')
    return {'planner_analysis': planner, 'behavior_analysis': behavior, 'status':'success'}


@advanced_router.post("/analyze", response_model=Dict[str, Any])
async def analyze_travel_query(
    request: AnalyzeRequest
) -> Dict[str, Any]:
    """
    Analyze travel query using Crew AI agents

    🤖 Activates:
    - Planner Agent: Strategic planning
    - Behavior Agent: Social analysis
    - Vector DB: FAISS semantic search

    Returns: Ranked hotel recommendations with analysis
    """
    try:
        logger.info("Legacy Gemini travel analysis requested")

        # Check cache
        cache_key = f"analysis:{request.query}:{request.parameters}"
        cached = get_cache(cache_key)
        if cached:
            logger.info("📦 Returning cached result")
            return cached

        # Run crew analysis
        result = analyze_with_agents(request)

        response = {
            "status": "success",
            "data": result,
            "agents_used": ["PlannerAgent", "BehaviorAgent"],
            "data_sources": ["Sample catalog tools"]
        }
        set_cache(cache_key, response)
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Analysis failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Travel analysis failed."
        )


@advanced_router.post("/search-hotels", response_model=Dict[str, Any])
async def search_hotels_vector(
    request: SearchRequest,
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """
    Semantic vector search for hotels using FAISS
    Searches curated sample hotel records, not live inventory.
    """
    try:
        logger.info("Legacy sample catalog vector search requested")

        # Perform vector search
        results = retriever.search(
            query=request.query,
            limit=request.limit,
            filters=request.filters
        )

        return {
            "status": "success",
            "query": request.query,
            "count": len(results),
            "results": results,
            "search_type": "semantic",
            "index": "FAISS",
            "dimension": 384
        }

    except Exception as e:
        logger.error(f"❌ Vector search failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Vector search failed."
        )


@advanced_router.get("/hotels", response_model=Dict[str, Any])
async def get_hotels(
    city: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    min_price: float = Query(0),
    max_price: float = Query(10000),
    safe_for_families: Optional[bool] = None,
    limit: int = Query(20, ge=1, le=100),
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """
    Get hotels with advanced filtering
    Filters applied on retrieved hotels
    """
    try:
        # Build query
        query_parts = []
        if city:
            query_parts.append(f"hotels in {city}")
        if country:
            query_parts.append(f"({country})")
        if safe_for_families:
            query_parts.append("family friendly")

        query = " ".join(query_parts) or "hotels"

        # Get hotels
        hotels = retriever.search(query, limit=limit, filters={"city": city, "country": country, "price_range": (min_price, max_price), "family_friendly": safe_for_families})

        # Apply filters
        filtered = [
            h for h in hotels
            if min_price <= h.get("price_per_night", 0) <= max_price
        ]

        return {
            "status": "success",
            "filters": {
                "city": city,
                "country": country,
                "price_range": (min_price, max_price),
                "safe_for_families": safe_for_families
            },
            "total": len(filtered),
            "hotels": filtered[:limit]
        }

    except Exception as e:
        logger.error(f"❌ Get hotels failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get hotels: {str(e)}"
        )


@advanced_router.get("/hotels/{hotel_id}", response_model=Dict[str, Any])
async def get_hotel_details(
    hotel_id: str,
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """Get detailed information about a specific hotel"""
    try:
        # Search for specific hotel
        results = retriever.search(f"hotel {hotel_id}", limit=1)

        if not results:
            raise HTTPException(status_code=404, detail="Hotel not found")

        return {
            "status": "success",
            "hotel": results[0]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get hotel details failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get hotel details: {str(e)}"
        )


@advanced_router.get("/safety", response_model=Dict[str, Any])
async def get_safety_info(
    city: str = Query(...),
    area: Optional[str] = None,
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """Get safety information for a city/area"""
    try:
        results = get_data_loader().get_safety_data({'city': city,'area': area})
        return {
            'status': 'success',
            'city': city,
            'area': area,
            'safety_data': results,
            'data_kind': 'sample',
            'verified_safety_guidance': False,
        }

    except Exception as e:
        logger.error(f"❌ Get safety info failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get safety info: {str(e)}"
        )


@advanced_router.post("/recommendations", response_model=Dict[str, Any])
async def get_recommendations(
    request: AnalyzeRequest
) -> Dict[str, Any]:
    """
    Get personalized recommendations based on traveler profile
    Runs configured Gemini planner and behavior agents.
    """
    try:
        # Run full analysis
        result = analyze_with_agents(request)

        return {
            "status": "success",
            "recommendations": result,
            "traveler_profile": request.parameters
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get recommendations failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get recommendations: {str(e)}"
        )


@advanced_router.get("/health", response_model=Dict[str, Any])
async def health_check(
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """Health check for travel API"""
    try:
        # Check vector DB
        test_results = retriever.search("test hotel", limit=1)

        return {
            "status": "healthy",
            "vector_db": "active",
            "documents_indexed": len(test_results) > 0,
            "gemini_configured": bool(settings.GEMINI_API_KEY)
        }

    except Exception as e:
        return {
            "status": "degraded",
            "error": str(e),
            "components": {
                "vector_db": "error",
                "gemini_configured": bool(settings.GEMINI_API_KEY)
            }
        }
