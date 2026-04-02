# backend/app/agents/behavior_agent.py

from app.services.behavior_analyzer import analyze_behavior
from app.services.intent_extractor import extract_intent


class BehaviorAgent:
    """
    Behavior Analysis Agent for Multi-Source RAG System
    
    Complements the Planning Agent by analyzing human behavior patterns
    and social characteristics of different travel destinations and accommodations.
    
    Travel Story Focus:
    - Understand what kind of travelers stay in different areas
    - Analyze crowd types and social atmosphere
    - Identify behavior patterns (party scene, peaceful, business, families, etc.)
    - Cultural insights and local interaction patterns
    - Safety implications based on area human behavior
    
    This agent extracts behavior signals from review data and safety metrics
    to provide comprehensive traveler profiles for different locations.
    """
    
    def __init__(self):
        self.context = {}
    
    def analyze_location_behavior(self, location: str, hotel_name: str = None) -> dict:
        """
        Analyze human behavior patterns for a specific location.
        
        Returns behavior profile including:
        - Dominant traveler types (backpackers, families, business, luxury, etc.)
        - Social atmosphere (peaceful, party, busy, intimate, etc.)
        - Crowd characteristics and intensity
        - Time patterns (when area is crowded/quiet)
        - Safety implications from behavior
        - Cultural interaction norms
        - Recommended personas for this location
        """
        
        behavior_profile = {
            "location": location,
            "hotel_name": hotel_name,
            "analysis": {
                "traveler_types": [],  # Detected traveler personas
                "social_atmosphere": None,  # peaceful/party/busy/intimate/mixed
                "crowd_intensity": None,  # low/medium/high
                "activity_level": None,  # quiet/moderate/active/very_active
                "time_patterns": {},  # When is it busy/quiet
                "cultural_interaction": None,  # isolating/engaging/interactive
                "behavioral_safety_score": 0,  # Based on behavior patterns
                "recommended_personas": [],  # Who would feel comfortable here
                "warnings": [],  # Behavioral concerns
                "insights": []  # Key behavioral insights
            }
        }
        
        try:
            # Extract behavioral signals from context
            behavior_profile["analysis"] = self._extract_behavior_signals(location, hotel_name)
            
        except Exception as e:
            print(f"[BehaviorAgent] Error analyzing behavior for {location}: {e}")
        
        return behavior_profile
    
    def _extract_behavior_signals(self, location: str, hotel_name: str) -> dict:
        """
        Internal method to extract behavior signals from review and safety data.
        """
        signals = {
            "traveler_types": [],
            "social_atmosphere": None,
            "crowd_intensity": None,
            "activity_level": None,
            "time_patterns": {},
            "cultural_interaction": None,
            "behavioral_safety_score": 0,
            "recommended_personas": [],
            "warnings": [],
            "insights": []
        }
        
        # This will be populated by connecting to behavior_analyzer service
        # which reads from review data
        
        return signals
    
    def assess_traveler_compatibility(self, user_profile: dict, location: dict) -> dict:
        """
        Assess how compatible a user profile is with location behavior patterns.
        
        Input:
        - user_profile: User's travel style, comfort level, language, etc.
        - location: Location's behavior patterns and characteristics
        
        Output:
        - compatibility_score: 0-100%
        - reasoning: Why this match works or doesn't work
        - warnings: Behavioral concerns for this user at this location
        - recommendations: How to make the best of this location
        """
        
        compatibility = {
            "compatibility_score": 0,
            "reasoning": [],
            "warnings": [],
            "recommendations": [],
            "best_times_to_visit": [],
            "personas_to_avoid": [],
            "cultural_prep_needed": False,
            "language_prep_needed": False
        }
        
        try:
            user_persona = user_profile.get("persona", "general")
            location_atmosphere = location.get("analysis", {}).get("social_atmosphere")
            
            # Matching logic
            if user_persona == "backpacker" and location_atmosphere in ["party", "active"]:
                compatibility["compatibility_score"] = 90
                compatibility["reasoning"].append("Great match for young traveler energy")
            elif user_persona == "family" and location_atmosphere in ["peaceful", "quiet"]:
                compatibility["compatibility_score"] = 85
                compatibility["reasoning"].append("Family-friendly atmosphere")
            elif user_persona == "business" and location_atmosphere in ["quiet", "business"]:
                compatibility["compatibility_score"] = 88
                compatibility["reasoning"].append("Professional setting")
            
            # Always check safety and language
            language_barrier = user_profile.get("language_barrier_risk", False)
            location_language_difficulty = location.get("analysis", {}).get("language_difficulty", False)
            
            if language_barrier and location_language_difficulty:
                compatibility["language_prep_needed"] = True
                compatibility["warnings"].append("Language barriers may be significant")
            
        except Exception as e:
            print(f"[BehaviorAgent] Error in compatibility assessment: {e}")
        
        return compatibility
    
    def get_area_behavior_summary(self, location: str) -> str:
        """
        Generate human-readable summary of area behavior patterns.
        Useful for inclusion in RAG responses.
        """
        
        summary = f"""
AREA BEHAVIOR ANALYSIS - {location}:

This location is characterized by specific human behavior patterns that affect 
the overall travel experience. Understanding these patterns helps you:
- Know what kind of travelers you'll meet
- Feel comfortable in the social atmosphere
- Avoid culture shock or unexpected situations
- Plan activities that match the area's vibe

Key behavioral dimensions have been analyzed to create a comprehensive profile
that informs our RAG recommendations about where you should stay.
        """.strip()
        
        return summary
