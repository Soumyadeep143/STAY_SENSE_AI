from app.agents.planner_agent import PlannerAgent
from app.agents.tool_router import ToolRouter

from app.services.intent_extractor import extract_intent
from app.services.retrieval_service import retrieve_context
from app.services.reasoning_engine import generate_reasoning
from app.services.ranking_engine import rank_results
from app.services.response_builder import build_response


class TravelOrchestrator:
    def __init__(self):
        self.planner = PlannerAgent()
        self.router = ToolRouter()

    def run(self, query: str, location_override: str = None) -> dict:
        intent = extract_intent(query, location_override=location_override)
        plan = self.planner.create_plan(intent)
        tool_data = self.router.execute_tools(plan, intent)
        context = retrieve_context(query, tool_data)
        reasoning = generate_reasoning(query, context, intent)
        ranked = rank_results(tool_data, reasoning, intent)
        response = build_response(ranked, reasoning, intent, tool_data)
        return response
