# backend/app/agents/planner_agent.py

class PlannerAgent:
    """
    Strategic Planning Agent for Multi-Source RAG System
    
    Analyzes user intent and creates a retrieval plan across multiple
    data sources: hotels, reviews, safety data, language barriers, and human behavior.
    
    Core Travel Story Features:
    - Find best hotels/places to stay
    - Understand surrounding safety (night safety, crime rates)
    - Analyze human behavior patterns in the area
    - Overcome language barriers
    - Multi-source semantic search using RAG
    """
    
    def __init__(self):
        pass

    def create_plan(self, intent: dict) -> dict:
        """
        Create a comprehensive retrieval plan based on user intent.
        
        Input intent includes:
        - priority: list of priorities (safety, budget, luxury, etc.)
        - persona: user profile (solo_female, family, business, etc.)
        - location: specific location preference
        - language_preference: user's language comfort
        
        Output plan specifies which data sources to query and how.
        """

        # Base multi-source RAG plan - ALL sources enabled by default
        # This ensures comprehensive travel recommendations
        plan = {
            # Core hotel recommendations (ALWAYS enabled)
            "hotels": True,
            "hotel_ratings": True,
            "room_types": True,
            
            # Guest behavior insights (ALWAYS enabled for user context)
            "reviews": True,
            "behavior_analysis": True,
            
            # Safety data (ALWAYS enabled for responsible travel)
            "safety": True,
            "crime_rates": True,
            "night_safety": True,
            "theft_risk": True,
            
            # Specific safety focus for vulnerable groups
            "female_traveler_safety": False,
            
            # Language and communication barriers
            "language": True,
            "language_barrier_assessment": True,
            
            # Geographical and accessibility data
            "geo": True,
            "accessibility": True,
            
            # Additional context sources
            "local_behavior_patterns": True,
            "area_warnings": True,
            "cultural_context": True,
            
            # RAG Ranking parameters
            "relevance_threshold": 0.6,
            "max_results": 10,
            "multi_source_fusion": True
        }

        # PRIORITY-BASED ADAPTATIONS
        priorities = intent.get("priority", [])
        persona = intent.get("persona", "general")
        location = intent.get("location", "")
        
        # Safety-first logic (especially important for vulnerable personas)
        if "safety" in priorities or persona == "solo_female" or persona == "family":
            plan["female_traveler_safety"] = True if persona == "solo_female" else False
            plan["safety"] = True
            plan["crime_rates"] = True
            plan["night_safety"] = True
            plan["theft_risk"] = True
            plan["area_warnings"] = True
            plan["relevance_threshold"] = 0.7  # Higher threshold for safety-critical queries
        
        # Budget considerations
        if "budget" in priorities:
            plan["price_filtering"] = True
            plan["budget_range"] = intent.get("budget_range", (0, 100))
        
        # Luxury considerations
        if "luxury" in priorities:
            plan["luxury_filtering"] = True
            plan["premium_amenities"] = True
        
        # Language barrier priority
        if "language_barrier" in priorities or persona == "elderly":
            plan["language"] = True
            plan["language_barrier_assessment"] = True
            plan["language_proximity"] = True  # Languages similar to user's native language
        
        # Location-specific adaptations
        if location:
            plan["location_filter"] = location
            plan["geo"] = True
            plan["local_behavior_patterns"] = True
            plan["area_warnings"] = True
        
        # Family considerations
        if persona == "family":
            plan["family_friendly_filtering"] = True
            plan["accessibility"] = True
            plan["area_safety"] = True
            plan["local_behavior_patterns"] = True  # Understanding crowd types
        
        # Business traveler
        if persona == "business":
            plan["business_amenities"] = True
            plan["geo"] = True  # Important for business districts
            plan["nightlife_assessment"] = False  # Less relevant
        
        # Backpacker
        if persona == "backpacker":
            plan["budget_filtering"] = True
            plan["social_atmosphere"] = True  # Youth scene analysis
            plan["behavior_analysis"] = True  # What kind of travelers stay here
        
        # Always prioritize multi-source fusion for comprehensive travel planning
        plan["multi_source_fusion"] = True
        plan["cross_source_ranking"] = True
        
        return plan