from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.agents.orchestrator import TravelOrchestrator
from app.services.cache_service import get_cache, set_cache
from app.core.security import verify_api_key
from app.core.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)

agent = TravelOrchestrator()


class QueryRequest(BaseModel):
    query: str
    location: str | None = None


@router.post("/analyze")
async def analyze(
    request: QueryRequest,
    x_api_key: str = Header(None)
):
    """
    Main endpoint:
    Query → Agent → Response
    """

    if x_api_key:
        verify_api_key(x_api_key)

    query = request.query.strip()
    location = request.location.strip() if request.location else None

    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    cache_key = f"{query}|{location or ''}"
    cached = get_cache(cache_key)
    if cached:
        logger.info(f"Cache hit for query: {cache_key}")
        return {"source": "cache", "data": cached}

    try:
        logger.info(f"Processing query: {cache_key}")
        result = agent.run(query, location_override=location)
        set_cache(cache_key, result)

        return {
            "source": "fresh",
            "data": result
        }

    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
