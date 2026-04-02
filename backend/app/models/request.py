# backend/app/models/request.py

from pydantic import BaseModel


class QueryRequest(BaseModel):
    query: str