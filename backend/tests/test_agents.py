# backend/tests/test_agents.py

from app.agents.planner_agent import PlannerAgent


def test_planner():
    agent = PlannerAgent()

    intent = {
        "persona": "solo_female",
        "priority": ["safety"]
    }

    plan = agent.create_plan(intent)

    assert plan["safety"] is True