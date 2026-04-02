"""
LangChain Multi-Agent Travel Recommendation Endpoints
Uses PlannerAgent and BehaviorAgent with integrated tool calling
"""

import logging
import json
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.agents.travel_crew import PlannerAgent, BehaviorAgent
from app.services.dynamic_data_loader import get_data_loader
from app.db.cache import get_cache, set_cache
from app.core.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["LangChain Agents"])

# Global agent instances (lazy loaded)
_planner_agent = None
_behavior_agent = None


def get_planner_agent() -> PlannerAgent:
    """Get or create planner agent"""
    global _planner_agent
    if _planner_agent is None:
        settings = get_settings()
        data_loader = get_data_loader()
        _planner_agent = PlannerAgent(settings.GEMINI_API_KEY, data_loader)
    return _planner_agent


def get_behavior_agent() -> BehaviorAgent:
    """Get or create behavior agent"""
    global _behavior_agent
    if _behavior_agent is None:
        settings = get_settings()
        data_loader = get_data_loader()
        _behavior_agent = BehaviorAgent(settings.GEMINI_API_KEY, data_loader)
    return _behavior_agent


# ==================== Request Models ====================

class TravelQueryRequest(BaseModel):
    """Travel query with persona and budget"""
    query: str
    persona: str = "solo"  # solo, solo_female, family, business, backpacker
    budget: str = "medium"  # budget, medium, luxury
    country: Optional[str] = None
    city: Optional[str] = None
    area: Optional[str] = None


class BehaviorAnalysisRequest(BaseModel):
    """Behavior analysis request"""
    location: str
    hotel: Optional[str] = None
    persona: str = "solo"


class AdvancedRecommendationRequest(BaseModel):
    """Advanced recommendation with all parameters"""
    query: str
    persona: str = "solo"
    budget: str = "medium"
    priority_safety: bool = False
    priority_language: bool = False
    required_amenities: List[str] = []
    country: Optional[str] = None
    city: Optional[str] = None
    area: Optional[str] = None


# ==================== Agent Endpoints ====================

@router.post("/planner/analyze")
async def planner_analyze(request: TravelQueryRequest):
    """
    Use Planner Agent for intelligent travel analysis
    
    Uses LangChain tool calling to:
    - Search hotels by location/budget
    - Analyze area safety
    - Retrieve guest reviews
    - Check language barriers
    - Rank recommendations
    """
    try:
        cache_key = f"planner_analysis:{request.query}:{request.persona}:{request.budget}"
        cached_result = None
        
        try:
            cached_result = get_cache(cache_key)
        except Exception as e:
            logger.warning(f"Cache get bypassed: {e}")
            
        if cached_result:
            return {
                "status": "success",
                "source": "cache",
                "analysis": cached_result if isinstance(cached_result, dict) else json.loads(cached_result)
            }
        
        # Get planner agent
        planner = get_planner_agent()
        
        # Analyze intent with tool calling
        result = planner.analyze_intent(
            query=request.query,
            persona=request.persona,
            budget=request.budget
        )
        
        # Cache result safely
        if result.get("status") == "success":
            try:
                set_cache(cache_key, result)
            except Exception as e:
                logger.warning(f"Cache set bypassed: {e}")
        
        return result
        
    except Exception as e:
        logger.error(f"Planner analysis error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Agent analysis failed: {str(e)}"
        )


@router.post("/behavior/analyze")
async def behavior_analyze(request: BehaviorAnalysisRequest):
    """
    Use Behavior Agent for compatibility analysis
    
    Performs:
    - Traveler profile analysis
    - Location vibe assessment
    - Persona-location compatibility matching
    - Social behavioral insights
    """
    try:
        cache_key = f"behavior_analysis:{request.location}:{request.persona}"
        cached_result = None
        
        try:
            cached_result = get_cache(cache_key)
        except Exception as e:
            logger.warning(f"Cache get bypassed: {e}")
            
        if cached_result:
            return {
                "status": "success",
                "source": "cache",
                "analysis": cached_result
            }
        
        # Get behavior agent
        behavior = get_behavior_agent()
        
        # Analyze behavior compatibility
        result = behavior.analyze_behavior(
            location=request.location,
            hotel=request.hotel or "",
            persona=request.persona
        )
        
        # Cache result safely
        if result.get("status") == "success":
            try:
                set_cache(cache_key, result)
            except Exception as e:
                logger.warning(f"Cache set bypassed: {e}")
        
        return result
        
    except Exception as e:
        logger.error(f"Behavior analysis error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Behavior analysis failed: {str(e)}"
        )


@router.post("/recommendations/advanced")
async def get_advanced_recommendations(request: AdvancedRecommendationRequest):
    """
    Get advanced recommendations using both agents
    
    Orchestrates:
    1. Planner Agent -> Search & filter hotels
    2. Behavior Agent -> Analyze compatibility
    3. Combined ranking with all factors
    """
    try:
        cache_key = f"advanced_rec:{request.query}:{request.persona}:{request.budget}"
        cached_result = None
        
        try:
            cached_result = get_cache(cache_key)
        except Exception as e:
            logger.warning(f"Cache get bypassed: {e}")
            
        if cached_result:
            return {
                "status": "success",
                "source": "cache",
                "recommendations": cached_result
            }
        
        # Step 1: Planner Agent -> Find hotels
        logger.info(f"Running Planner Agent for query: {request.query}")
        planner = get_planner_agent()
        planner_result = planner.analyze_intent(
            query=request.query,
            persona=request.persona,
            budget=request.budget
        )
        
        if planner_result["status"] != "success":
            raise ValueError(f"Planner failed: {planner_result.get('error')}")
        
        # Step 2: Behavior Agent -> Analyze compatibility
        location = request.city or request.country or "recommended location"
        logger.info(f"Running Behavior Agent for location: {location}")
        behavior = get_behavior_agent()
        behavior_result = behavior.analyze_behavior(
            location=location,
            hotel="",
            persona=request.persona
        )
        
        if behavior_result["status"] != "success":
            raise ValueError(f"Behavior analysis failed: {behavior_result.get('error')}")
        
        # Step 3: Combine results
        combined_recommendations = {
            "query_analysis": planner_result["analysis"],
            "behavior_analysis": behavior_result["analysis"],
            "combined_insights": {
                "persona": request.persona,
                "budget": request.budget,
                "location": location,
                "search_parameters": {
                    "priority_safety": request.priority_safety,
                    "priority_language": request.priority_language,
                    "required_amenities": request.required_amenities
                }
            }
        }
        
        # Cache combined result safely
        try:
            set_cache(cache_key, combined_recommendations)
        except Exception as e:
            logger.warning(f"Cache set bypassed: {e}")
        
        return {
            "status": "success",
            "source": "freshly_generated",
            "recommendations": combined_recommendations
        }
        
    except Exception as e:
        logger.error(f"Advanced recommendations error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Recommendations failed: {str(e)}"
        )


@router.get("/status")
async def agent_status():
    """Check agent system status"""
    try:
        planner = get_planner_agent()
        behavior = get_behavior_agent()
        data_loader = get_data_loader()
        
        stats = data_loader.get_csv_file_stats()
        
        return {
            "status": "healthy",
            "agents": {
                "planner": "ready",
                "behavior": "ready"
            },
            "data_loader": {
                "hotels": stats.get("hotels", {}).get("count", 0),
                "reviews": stats.get("reviews", {}).get("count", 0),
                "safety_records": stats.get("safety", {}).get("count", 0),
                "countries": stats.get("countries", 0)
            },
            "message": "LangChain agent system fully operational"
        }
    except Exception as e:
        logger.error(f"Status check error: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


@router.post("/query")
async def query_agents(
    query: str = Query(..., description="Natural language travel query"),
    persona: str = Query("solo", description="Traveler persona"),
    use_behavior: bool = Query(False, description="Also run behavior analysis")
):
    """
    Simple endpoint for quick agent queries
    
    Automatically calls appropriate agents based on parameters
    """
    try:
        planner = get_planner_agent()
        result = planner.analyze_intent(query, persona, "medium")
        
        if use_behavior and result["status"] == "success":
            behavior = get_behavior_agent()
            behavior_result = behavior.analyze_behavior(
                location="recommended",
                hotel="",
                persona=persona
            )
            result["behavior_analysis"] = behavior_result.get("analysis", "")
        
        return result
        
    except Exception as e:
        logger.error(f"Query error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
