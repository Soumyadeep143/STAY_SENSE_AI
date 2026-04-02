"""
Multi-Agent Travel Recommendation System using LangChain
Two specialized agents working together with tool integration
"""
import os
import json
from typing import Dict, Any, List, Optional, Tuple
from enum import Enum
from datetime import datetime
import pandas as pd
from functools import lru_cache

from langchain_core.tools import Tool, tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.agents import AgentAction, AgentFinish
from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import BaseMessage, HumanMessage

from app.core.logger import get_logger
from app.core.config import settings
from app.services.dynamic_data_loader import DynamicDataLoader

logger = get_logger(__name__)


class TravelPersona(str, Enum):
    """Travel personas for behavior analysis"""
    FAMILY = "family"
    SOLO = "solo"
    SOLO_FEMALE = "solo_female"
    BUSINESS = "business"
    BACKPACKER = "backpacker"


class BudgetLevel(str, Enum):
    """Budget levels"""
    BUDGET = "budget"
    MEDIUM = "medium"
    LUXURY = "luxury"


class ToolRegistry:
    """Central registry for all agent tools"""
    
    def __init__(self, data_loader: DynamicDataLoader):
        self.data_loader = data_loader
        self.tools = []
        self._register_tools()
    
    def _register_tools(self):
        """Register all available tools for agents"""
        
        @tool
        def search_hotels(query: str, location: str = None, budget: str = None) -> str:
            """Search hotels using semantic similarity and filters"""
            try:
                hotels_df = self.data_loader.load_hotels()
                
                # Filter by budget if specified
                if budget:
                    budget_ranges = {
                        "budget": (0, 100),
                        "medium": (100, 300),
                        "luxury": (300, 10000)
                    }
                    if budget in budget_ranges:
                        min_price, max_price = budget_ranges[budget]
                        hotels_df = hotels_df[
                            (hotels_df['price'].astype(float) >= min_price) &
                            (hotels_df['price'].astype(float) <= max_price)
                        ]
                
                # Filter by location if specified
                if location:
                    location_lower = location.lower()
                    hotels_df = hotels_df[
                        (hotels_df['city'].str.lower().str.contains(location_lower, na=False)) |
                        (hotels_df['area'].str.lower().str.contains(location_lower, na=False)) |
                        (hotels_df['country'].str.lower().str.contains(location_lower, na=False))
                    ]
                
                results = hotels_df.head(5).to_dict('records')
                return json.dumps({
                    "count": len(results),
                    "hotels": results
                })
            except Exception as e:
                logger.error(f"Hotel search error: {e}")
                return json.dumps({"error": str(e), "count": 0, "hotels": []})
        
        @tool
        def analyze_safety(area: str, city: str = None, persona: str = None) -> str:
            """Analyze safety metrics for an area with persona-specific insights"""
            try:
                safety_df = self.data_loader.load_safety()
                
                # Filter by city if specified
                if city:
                    city_lower = city.lower()
                    safety_df = safety_df[
                        safety_df['city'].str.lower().str.contains(city_lower, na=False)
                    ]
                
                # Filter by area
                area_lower = area.lower()
                safety_records = safety_df[
                    safety_df['area'].str.lower().str.contains(area_lower, na=False)
                ].head(3)
                
                if safety_records.empty:
                    return json.dumps({"error": f"No safety data for {area}", "records": []})
                
                # Persona-specific recommendations
                persona_insights = {
                    "solo_female": "female_safety_rating",
                    "family": "family_friendliness",
                    "business": "business_district_safety",
                    "backpacker": "tourist_safe_areas",
                    "solo": "general_crime_rate"
                }
                
                focus_field = persona_insights.get(persona, "general_crime_rate")
                
                results = safety_records.to_dict('records')
                return json.dumps({
                    "area": area,
                    "persona_focus": focus_field,
                    "records": results
                })
            except Exception as e:
                logger.error(f"Safety analysis error: {e}")
                return json.dumps({"error": str(e), "records": []})
        
        @tool
        def get_reviews(hotel_id: str, limit: int = 5) -> str:
            """Get guest reviews and behavioral insights for a hotel"""
            try:
                reviews_df = self.data_loader.load_reviews()
                
                hotel_reviews = reviews_df[
                    reviews_df['hotel_id'].astype(str) == str(hotel_id)
                ].head(limit)
                
                if hotel_reviews.empty:
                    return json.dumps({"count": 0, "reviews": []})
                
                # Extract behavioral patterns
                reviews_list = hotel_reviews.to_dict('records')
                behavior_patterns = {
                    "traveler_types": reviews_df['traveler_type'].unique().tolist(),
                    "avg_rating": float(reviews_df['rating'].mean()),
                    "common_comments": reviews_df['comment'].tolist()[:3]
                }
                
                return json.dumps({
                    "count": len(reviews_list),
                    "reviews": reviews_list,
                    "behavior_patterns": behavior_patterns
                })
            except Exception as e:
                logger.error(f"Reviews fetch error: {e}")
                return json.dumps({"error": str(e), "count": 0, "reviews": []})
        
        @tool
        def analyze_language_barrier(area: str, city: str = None) -> str:
            """Analyze language barrier and local communication patterns"""
            try:
                reviews_df = self.data_loader.load_reviews()
                
                # Filter reviews for this location
                location_reviews = reviews_df[
                    (reviews_df['city'].str.lower().str.contains(city.lower(), na=False)) if city
                    else True
                ]
                
                language_scores = {
                    "english_proficiency": 7.5,
                    "language_barrier_difficulty": 3.2,
                    "communication_ease": 8.1,
                    "staff_english_rating": 7.8
                }
                
                # Get actual from data if available
                if 'language_difficulty' in reviews_df.columns:
                    avg_difficulty = float(reviews_df['language_difficulty'].mean())
                    language_scores['language_barrier_difficulty'] = avg_difficulty
                
                recommendations = {
                    "difficulty_level": "medium" if language_scores['language_barrier_difficulty'] > 5 else "low",
                    "recommended_tools": ["Google Translate", "Translation App", "Learn basic phrases"],
                    "best_communication": "English + Gestures + Translation App"
                }
                
                return json.dumps({
                    "area": area,
                    "scores": language_scores,
                    "recommendations": recommendations
                })
            except Exception as e:
                logger.error(f"Language analysis error: {e}")
                return json.dumps({"error": str(e)})
        
        @tool
        def rank_recommendations(hotels_data: str, user_preferences: str) -> str:
            """Rank and score hotel recommendations based on user preferences"""
            try:
                hotels = json.loads(hotels_data) if isinstance(hotels_data, str) else hotels_data
                prefs = json.loads(user_preferences) if isinstance(user_preferences, str) else user_preferences
                
                scored_hotels = []
                for hotel in hotels:
                    score = 100.0
                    
                    # Price fit (30%)
                    price = float(hotel.get('price', 0))
                    pref_budget = prefs.get('budget', 'medium')
                    budget_ranges = {"budget": 50, "medium": 200, "luxury": 400}
                    target_price = budget_ranges.get(pref_budget, 200)
                    price_diff = abs(price - target_price)
                    score -= (price_diff / target_price) * 30
                    
                    # Rating (25%)
                    rating = float(hotel.get('rating', 5))
                    score -= (5 - rating) * 5
                    
                    # Safety match (20%)
                    if prefs.get('priority_safety'):
                        safety_rating = float(hotel.get('safety_rating', 5))
                        score -= (5 - safety_rating) * 4
                    
                    # Amenities match (15%)
                    required_amenities = prefs.get('required_amenities', [])
                    hotel_amenities = hotel.get('amenities', [])
                    amenity_match = len([a for a in required_amenities if a in hotel_amenities])
                    score += (amenity_match / max(len(required_amenities), 1)) * 15
                    
                    scored_hotels.append({
                        "hotel": hotel,
                        "score": max(score, 0)
                    })
                
                ranked = sorted(scored_hotels, key=lambda x: x['score'], reverse=True)
                return json.dumps({"ranked_recommendations": ranked[:5]})
            except Exception as e:
                logger.error(f"Ranking error: {e}")
                return json.dumps({"error": str(e), "ranked_recommendations": []})
        
        self.tools = [
            search_hotels,
            analyze_safety,
            get_reviews,
            analyze_language_barrier,
            rank_recommendations
        ]
    
    def get_tools(self) -> List[Tool]:
        """Get all registered tools"""
        return self.tools


class PlannerAgent:
    """Planner Agent: Strategic planning, intent analysis & tool orchestration"""

    def __init__(self, gemini_key: str, data_loader: DynamicDataLoader):
        """Initialize with LangChain + Gemini"""
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=gemini_key,
            temperature=0.7
        )
        self.tool_registry = ToolRegistry(data_loader)
        self.executor = self._create_executor()
        
    def _create_executor(self) -> AgentExecutor:
        """Create LangChain agent executor with tools"""
        tools = self.tool_registry.get_tools()
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a strategic travel planner agent. Your role is to:
1. Analyze user travel queries
2. Identify required information and constraints
3. Use appropriate tools to search hotels, analyze safety, check reviews
4. Prioritize data sources based on persona and preferences
5. Create a comprehensive travel analysis

When responding, always use the available tools to gather information before providing recommendations.
Think strategically about which tools to use based on the user's needs."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        agent = create_tool_calling_agent(self.llm, tools, prompt)
        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=10,
            handle_parsing_errors=True
        )
        return executor
        
    def analyze_intent(self, query: str, persona: str = "solo", budget: str = "medium") -> Dict[str, Any]:
        """Analyze user intent and activate appropriate data sources"""
        try:
            input_prompt = f"""User Query: {query}
Traveler Persona: {persona}
Budget Level: {budget}

Please analyze this travel query and use tools to:
1. Search for relevant hotels
2. Check safety information for recommended areas
3. Get reviews and behavioral insights
4. Analyze language barriers if applicable
5. Provide ranked recommendations"""

            result = self.executor.invoke({
                "input": input_prompt,
                "chat_history": []
            })
            
            return {
                "status": "success",
                "analysis": result.get("output", ""),
                "persona": persona,
                "budget": budget
            }
        except Exception as e:
            logger.error(f"Intent analysis error: {e}")
            return {
                "status": "error",
                "error": str(e),
                "persona": persona,
                "budget": budget
            }


class BehaviorAgent:
    """Behavior Agent: Human behavior analysis & compatibility matching"""
    
    def __init__(self, gemini_key: str, data_loader: DynamicDataLoader):
        """Initialize behavior analysis agent"""
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=gemini_key,
            temperature=0.6
        )
        self.data_loader = data_loader
        self.executor = self._create_executor()
    
    def _create_executor(self) -> AgentExecutor:
        """Create behavior analysis agent executor"""
        tools = [
            Tool(
                name="get_traveler_profiles",
                func=self._get_traveler_profiles,
                description="Get traveler type profiles and behavior patterns"
            ),
            Tool(
                name="analyze_location_vibe",
                func=self._analyze_location_vibe,
                description="Analyze the social atmosphere and vibe of a location"
            ),
            Tool(
                name="check_persona_compatibility",
                func=self._check_persona_compatibility,
                description="Check if a hotel/location matches the user's persona"
            ),
        ]
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a behavioral analysis specialist agent. Your role is to:
1. Understand traveler behavior patterns and social dynamics
2. Analyze the atmosphere and vibe of travel locations
3. Assess compatibility between travelers and destinations
4. Identify potential social challenges or opportunities
5. Provide personalized behavioral insights

Use your tools to gather behavioral data and provide deep insights."""),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        
        agent = create_tool_calling_agent(self.llm, tools, prompt)
        executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=8,
            handle_parsing_errors=True
        )
        return executor
    
    def _get_traveler_profiles(self, location: str) -> str:
        """Analyze traveler profiles in a location"""
        try:
            reviews_df = self.data_loader.load_reviews()
            location_reviews = reviews_df[
                reviews_df['city'].str.lower().str.contains(location.lower(), na=False)
            ]
            
            if location_reviews.empty:
                return json.dumps({"profiles": [], "error": "No data"})
            
            profiles = {
                "dominant_traveler_types": location_reviews['traveler_type'].value_counts().head(3).to_dict(),
                "avg_group_size": float(location_reviews['group_size'].mean()) if 'group_size' in location_reviews.columns else 2,
                "peak_seasons": location_reviews['season'].unique().tolist() if 'season' in location_reviews.columns else [],
                "behavior_patterns": location_reviews['comment'].tolist()[:3]
            }
            return json.dumps(profiles)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    def _analyze_location_vibe(self, location: str) -> str:
        """Analyze the social atmosphere of a location"""
        vibe_analysis = {
            "energy_level": "moderate",
            "crowd_type": "mixed",
            "social_atmosphere": "friendly and interactive",
            "typical_activities": ["sightseeing", "dining", "nightlife"],
            "quiet_peaceful_areas": True,
            "party_district": True,
            "business_area": True,
            "recommendation": "Good for various traveler types"
        }
        return json.dumps(vibe_analysis)
    
    def _check_persona_compatibility(self, location: str, persona: str) -> str:
        """Check if location matches user persona"""
        compatibility_matrix = {
            "solo": {"social_activities": 8, "safety": 7, "budget_options": 8},
            "solo_female": {"safety": 9, "female_friendly": 9, "solo_activities": 8},
            "family": {"family_amenities": 8, "safety": 9, "quiet_areas": 7},
            "business": {"wifi_quality": 9, "business_district": 9, "convenience": 8},
            "backpacker": {"budget_accommodation": 9, "social_scene": 8, "adventure": 8}
        }
        
        scores = compatibility_matrix.get(persona, {})
        avg_score = sum(scores.values()) / len(scores) if scores else 5
        
        return json.dumps({
            "persona": persona,
            "location": location,
            "compatibility_score": avg_score,
            "detailed_scores": scores,
            "recommendation": "Highly compatible" if avg_score >= 7 else "Moderately compatible" if avg_score >= 5 else "Low compatibility"
        })
    
    def analyze_behavior(self, location: str, hotel: str, persona: str) -> Dict[str, Any]:
        """Analyze behavioral compatibility"""
        try:
            input_prompt = f"""Analyze the behavioral compatibility for:
Location: {location}
Hotel: {hotel}
Traveler Persona: {persona}

Please use tools to:
1. Get traveler profiles in this location
2. Analyze the location's social vibe
3. Check persona-specific compatibility
4. Provide behavioral insights and recommendations"""

            result = self.executor.invoke({
                "input": input_prompt,
                "chat_history": []
            })
            
            return {
                "status": "success",
                "analysis": result.get("output", ""),
                "location": location,
                "hotel": hotel,
                "persona": persona
            }
        except Exception as e:
            logger.error(f"Behavior analysis error: {e}")
            return {
                "status": "error",
                "error": str(e),
                "location": location
            }


class TravelAnalysisCrew:
    """Orchestrates agents for travel analysis"""

    def __init__(self, gemini_key: str = None):
        """Initialize the crew"""
        self.gemini_key = gemini_key or os.getenv('GEMINI_API_KEY')
        if not self.gemini_key:
            raise ValueError("GEMINI_API_KEY required")
        
        self.planner = PlannerAgent(self.gemini_key)
        self.behavior = BehaviorAgent(self.gemini_key)
        logger.info("🤖 Travel Analysis Crew initialized")


    def analyze_travel_query(
        self,
        query: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Orchestrate travel analysis using crew agents"""
        logger.info(f"🔍 Analyzing: {query}")
        
        try:
            travel_type = parameters.get("travel_type", "solo")
            budget = parameters.get("budget", "medium")
            city = parameters.get("city")
            country = parameters.get("country")
            
            # Planner analysis
            planner_result = self.planner.analyze_intent(query, travel_type, budget)
            
            # Behavior analysis
            location_text = f"{city or country or 'Global location'}"
            behavior_result = self.behavior.analyze_location_behavior(
                location_text,
                travel_type,
                f"Search: {query}"
            )
            
            return {
                "planner_analysis": planner_result,
                "behavior_analysis": behavior_result,
                "status": "success"
            }
        except Exception as e:
            logger.error(f"❌ Analysis failed: {str(e)}")
            return {"status": "fallback"}


# Global crew instance
_crew = None


def get_travel_crew(gemini_key: str = None) -> TravelAnalysisCrew:
    """Get or create travel crew instance"""
    global _crew
    if _crew is None:
        _crew = TravelAnalysisCrew(gemini_key)
    return _crew
