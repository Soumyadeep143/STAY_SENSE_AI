#!/usr/bin/env python
"""
Main entry point for StaySense AI backend server
Runs from: python main.py
"""
import os
import sys

# Add backend app to path so imports work correctly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import uvicorn
from app.main import app
from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

if __name__ == "__main__":
    logger.info(f"🚀 Starting {settings.APP_NAME}...")
    logger.info(f"📍 Environment: {settings.ENVIRONMENT}")
    logger.info(f"🔧 Debug: {settings.DEBUG}")
    logger.info(f"🌐 API: http://localhost:{settings.PORT}")
    
    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
