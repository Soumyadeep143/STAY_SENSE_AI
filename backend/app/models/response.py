# backend/app/models/response.py

from pydantic import BaseModel
from typing import List, Dict, Any


class Hotel(BaseModel):
    hotel: str
    score: float
    safety: float
    price: float


class TravelResponse(BaseModel):
    area: str
    top_stays: List[Hotel]
    insight: str
    verdict: str