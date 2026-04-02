# backend/app/core/security.py

from fastapi import HTTPException

API_KEY = "dev-secret-key"  # move to env later


def verify_api_key(key: str):
    if key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized")