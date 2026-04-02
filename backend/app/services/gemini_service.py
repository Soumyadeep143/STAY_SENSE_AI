"""
Gemini API Service for intelligent travel recommendations using Google's AI
Provides semantic understanding and intelligent ranking of travel options
"""

import json
import logging
from typing import Dict, List, Optional, Any
from app.core.config import settings

logger = logging.getLogger(__name__)

# Try old google.generativeai first (more stable), then new google.genai
try:
    from google import generativeai as genai
    USE_NEW_GENAI = False
except ImportError:
    try:
        import google.genai as genai
        USE_NEW_GENAI = True
    except ImportError:
        genai = None
        USE_NEW_GENAI = False


class GeminiService:
    """Service for interacting with Google Gemini API"""

    def __init__(self):
        """Initialize Gemini service with API key"""
        if not settings.GEMINI_API_KEY or not genai:
            logger.warning("GEMINI_API_KEY not configured or genai not available. Gemini features will be limited.")
            self.enabled = False
            self.model = None
        else:
            try:
                if not USE_NEW_GENAI:
                    # Old google.generativeai API - has configure() and GenerativeModel()
                    genai.configure(api_key=settings.GEMINI_API_KEY)
                    self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
                    self.enabled = True
                    logger.info(f"✓ Gemini service initialized successfully with model: {settings.GEMINI_MODEL}")
                else:
                    # New google.genai API - different initialization
                    logger.warning("New google.genai API detected. Some features may be limited.")
                    self.enabled = False
                    self.model = None
            except Exception as e:
                logger.error(f"Failed to initialize Gemini: {e}")
                self.enabled = False
                self.model = None

    async def analyze_travel_intent(self, query: str, filters: Dict) -> Dict[str, Any]:
        """
        Analyze user travel intent and generate intelligent recommendations

        Args:
            query: Natural language travel query
            filters: Pre-applied filters (country, city, area, budget, etc)

        Returns:
            Dict with analysis results and recommendations
        """
        if not self.enabled:
            return {"error": "Gemini service not available"}

        try:
            prompt = f"""
Analyze this travel query and provide intelligent recommendations:

Query: {query}
Current Filters: {json.dumps(filters, indent=2)}

CRITICAL INSTRUCTIONS:
1. Identify the traveler's primary concerns (safety, budget, culture, comfort, accessibility, language)
2. Evaluate if current filters match the intent
3. Suggest optimal locations based on the query
4. Provide specific safety and behavior insights for recommended areas
5. Rate locations 1-10 based on query match

Format response as valid JSON with these keys:
- traveler_profile (string describing the traveler type)
- primary_concerns (list of top 3 concerns)
- location_suggestions (list of 3-5 suggested cities with match_score 0-10)
- safety_highlights (dict with safety metrics for each suggested city)
- cultural_fit (explanation of how locations match traveler preference)
- language_consideration (assessment of language barriers)
- budget_assessment (is suggested budget appropriate?)
"""

            response = await self._call_gemini(prompt)
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                analysis_json = response[json_start:json_end]
                return json.loads(analysis_json)
            else:
                return {"analysis": response}

        except Exception as e:
            logger.error(f"Error analyzing travel intent: {e}")
            return {"error": str(e)}

    async def rank_hotels(self, hotels: List[Dict], query: str, profile: Dict) -> List[Dict]:
        """
        Use Gemini to intelligently rank hotels based on traveler profile and query

        Args:
            hotels: List of hotel dicts with all details
            query: Original travel query
            profile: Traveler profile with preferences

        Returns:
            Ranked list of hotels with reasoning
        """
        if not self.enabled:
            return hotels  # Return unranked if Gemini unavailable

        try:
            hotels_json = json.dumps(hotels[:15], indent=2)  # Limit to 15 for context

            prompt = f"""
Rank these {len(hotels)} hotels for this traveler:

TRAVELER PROFILE:
- Type: {profile.get('type', 'general')}
- Budget: ${profile.get('budget_min', '0')}-${profile.get('budget_max', 'unlimited')}/night
- Concerns: {', '.join(profile.get('concerns', []))}
- Solo Female: {profile.get('solo_female', False)}
- With Family: {profile.get('family', False)}

ORIGINAL QUERY: {query}

HOTELS TO RANK:
{hotels_json}

For each hotel, provide:
1. Overall compatibility score (1-10)
2. Why it's good/bad for this traveler
3. Specific consideration (safety, language, family, etc)
4. Ranking reason in 1-2 sentences

Format as JSON array with keys: [hotel_name, rank_score, reason, match_percentage]
Focus on what matters to THIS traveler, not generic ratings.
"""

            response = await self._call_gemini(prompt)
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            
            if json_start >= 0 and json_end > json_start:
                rankings_json = response[json_start:json_end]
                rankings = json.loads(rankings_json)
                
                # Apply rankings to original hotel list
                ranked_hotels = []
                for ranking in rankings:
                    hotel_match = next((h for h in hotels if h.get('hotel_name') == ranking.get('hotel_name')), None)
                    if hotel_match:
                        hotel_match['gemini_score'] = ranking.get('rank_score', 5)
                        hotel_match['gemini_reason'] = ranking.get('reason', '')
                        ranked_hotels.append(hotel_match)
                
                return sorted(ranked_hotels, key=lambda x: x.get('gemini_score', 0), reverse=True)
            
            return hotels

        except Exception as e:
            logger.error(f"Error ranking hotels with Gemini: {e}")
            return hotels

    async def generate_recommendation_narrative(self, hotel: Dict, profile: Dict) -> str:
        """
        Generate a personalized recommendation narrative for a specific hotel

        Args:
            hotel: Hotel details
            profile: Traveler profile

        Returns:
            Narrative text explaining why this hotel is recommended
        """
        if not self.enabled:
            return "Hotel available at this location."

        try:
            prompt = f"""
Write a 2-3 sentence personalized recommendation for this traveler:

TRAVELER:
- Type: {profile.get('type')}
- {' - Solo Female: Yes' if profile.get('solo_female') else ''}
- {' - Traveling with Family' if profile.get('family') else ''}
- Concerns: {', '.join(profile.get('concerns', []))}

HOTEL:
- Name: {hotel.get('hotel_name')}
- City: {hotel.get('city')}, {hotel.get('country')}
- Area: {hotel.get('area')}
- Price: ${hotel.get('price_usd')}/night
- Rating: {hotel.get('rating')}/10
- English Friendly: {hotel.get('english_friendly')}
- Family Safe: {hotel.get('family_friendly')}

Write a compelling reason why THIS traveler would love THIS hotel.
Focus on their specific concerns and preferences.
"""

            return await self._call_gemini(prompt)

        except Exception as e:
            logger.error(f"Error generating narrative: {e}")
            return ""

    async def _call_gemini(self, prompt: str) -> str:
        """Make async call to Gemini API"""
        try:
            response = self.model.generate_content(prompt)
            return response.text if response.text else ""
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise


# Singleton instance
_gemini_service: Optional[GeminiService] = None


def get_gemini_service() -> GeminiService:
    """Get or create Gemini service singleton"""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
