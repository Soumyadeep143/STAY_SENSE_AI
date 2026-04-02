# backend/app/middleware/error_handler.py

from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.logger import get_logger

logger = get_logger("error-handler")


def add_exception_handlers(app):

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled error: {str(exc)}")

        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "message": str(exc)
            }
        )