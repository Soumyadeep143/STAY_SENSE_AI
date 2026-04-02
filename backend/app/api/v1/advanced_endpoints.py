"""
Advanced Travel API Endpoints with Crew AI and Vector DB
Handles intelligent travel recommendations with multi-source RAG
"""
from typing import Dict, Any, Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from app.core.logger import get_logger
from app.agents.travel_crew import TravelAnalysisCrew
from app.rag.retriever import RAGRetriever
from app.db.cache import cache_get, cache_set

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
_travel_crew: Optional[TravelAnalysisCrew] = None


def get_rag_retriever() -> RAGRetriever:
    """Lazy load RAG retriever"""
    global _rag_retriever
    if _rag_retriever is None:
        logger.info("🔄 Loading RAG Retriever...")
        _rag_retriever = RAGRetriever()
    return _rag_retriever


def get_travel_crew() -> TravelAnalysisCrew:
    """Lazy load Travel Analysis Crew"""
    global _travel_crew
    if _travel_crew is None:
        logger.info("🔄 Loading Travel Analysis Crew...")
        rag = get_rag_retriever()
        _travel_crew = TravelAnalysisCrew(rag_retriever=rag)
    return _travel_crew


@advanced_router.post("/analyze", response_model=Dict[str, Any])
async def analyze_travel_query(
    request: AnalyzeRequest,
    crew: TravelAnalysisCrew = Depends(get_travel_crew)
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
        logger.info(f"📍 Analyzing: {request.query}")

        # Check cache
        cache_key = f"analysis:{request.query}:{request.parameters}"
        cached = cache_get(cache_key)
        if cached:
            logger.info("📦 Returning cached result")
            return cached

        # Run crew analysis
        result = crew.analyze_travel_query(
            query=request.query,
            parameters=request.parameters
        )

        # Cache result
        cache_set(cache_key, result, ttl=3600)

        return {
            "status": "success",
            "data": result,
            "agents_used": ["PlannerAgent", "BehaviorAgent"],
            "data_sources": ["FAISS VectorDB", "Hotel Data", "Safety Data", "Review Data"]
        }

    except Exception as e:
        logger.error(f"❌ Analysis failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


@advanced_router.post("/search-hotels", response_model=Dict[str, Any])
async def search_hotels_vector(
    request: SearchRequest,
    retriever: RAGRetriever = Depends(get_rag_retriever)
) -> Dict[str, Any]:
    """
    Semantic vector search for hotels using FAISS
    Searches across 400+ enriched hotel documents
    """
    try:
        logger.info(f"🔍 Vector search: {request.query}")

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
            detail=f"Search failed: {str(e)}"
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
        hotels = retriever.search(query, limit=limit)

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
        query = f"safety {city}"
        if area:
            query += f" {area}"

        results = retriever.search(query, limit=5)

        return {
            "status": "success",
            "city": city,
            "area": area,
            "safety_data": results
        }

    except Exception as e:
        logger.error(f"❌ Get safety info failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get safety info: {str(e)}"
        )


@advanced_router.post("/recommendations", response_model=Dict[str, Any])
async def get_recommendations(
    request: AnalyzeRequest,
    crew: TravelAnalysisCrew = Depends(get_travel_crew)
) -> Dict[str, Any]:
    """
    Get personalized recommendations based on traveler profile
    Uses complete crew analysis with vector search
    """
    try:
        # Run full analysis
        result = crew.analyze_travel_query(
            query=request.query,
            parameters=request.parameters
        )

        return {
            "status": "success",
            "recommendations": result,
            "traveler_profile": request.parameters
        }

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
            "agents": {
                "planner": "ready",
                "behavior": "ready"
            }
        }

    except Exception as e:
        return {
            "status": "degraded",
            "error": str(e),
            "components": {
                "vector_db": "error",
                "agents": "ready"
            }
        }
