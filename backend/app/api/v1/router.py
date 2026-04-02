# backend/app/api/v1/router.py

from fastapi import APIRouter
from app.api.v1 import gemini_endpoints, langchain_agents_endpoints

api_router = APIRouter()

# Include LangChain Agents endpoints (PRIMARY - Planner + Behavior agents)
api_router.include_router(
    langchain_agents_endpoints.router
)

# Include Gemini + Dynamic Data Loader endpoints
api_router.include_router(
    gemini_endpoints.router
)