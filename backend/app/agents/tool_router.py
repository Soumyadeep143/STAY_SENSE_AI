# backend/app/agents/tool_router.py

from app.tools.hotel_tool import get_hotels
from app.tools.review_tool import get_reviews
from app.tools.safety_tool import get_safety_data
from app.tools.geo_tool import get_geo_data
from app.tools.language_tool import get_languages


class ToolRouter:
    def __init__(self):
        self.tool_map = {
            "hotels": get_hotels,
            "reviews": get_reviews,
            "safety": get_safety_data,
            "geo": get_geo_data,
            "language": get_languages
        }

    def execute_tools(self, plan: dict, intent: dict) -> dict:
        """
        Executes selected tools dynamically.
        """

        results = {}

        for tool_name, should_run in plan.items():
            if should_run and tool_name in self.tool_map:
                try:
                    results[tool_name] = self.tool_map[tool_name](intent)
                except Exception as e:
                    # fallback safe execution
                    results[tool_name] = {"error": str(e)}

        return results