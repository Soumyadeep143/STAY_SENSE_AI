# backend/app/middleware/logging_middleware.py

import time
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from app.core.logger import get_logger
from app.middleware.metrics import record_metrics
logger = get_logger("api-logger")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()

        try:
            response = await call_next(request)

            duration = round((time.time() - start_time) * 1000, 2)
            record_metrics(duration)

            logger.info(
                f'{{"method":"{request.method}",'
                f'"path":"{request.url.path}",'
                f'"status":{response.status_code},'
                f'"duration_ms":{duration}}}'
            )

            return response

        except Exception as e:
            duration = round((time.time() - start_time) * 1000, 2)
            record_metrics(duration)

            logger.error(
                f'{{"method":"{request.method}",'
                f'"path":"{request.url.path}",'
                f'"error":"{str(e)}",'
                f'"duration_ms":{duration}}}'
            )

            raise e