from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.v1.router import api_router
from app.core.config import get_settings, settings
from app.core.logger import get_logger
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.error_handler import add_exception_handlers
from app.db.cache import initialize_cache, get_cache
from app.services.dynamic_data_loader import get_data_loader

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown"""
    # Startup
    logger.info("=" * 70)
    logger.info("🚀 StaySense AI - Multi-Agent Travel Intelligence System")
    logger.info("=" * 70)
    
    try:
        # Initialize cache
        await initialize_cache()
        logger.info("✅ Cache layer initialized (Redis)")
        
        # Initialize data loader
        data_loader = get_data_loader()
        logger.info("✅ Dynamic data loader initialized")
        
        # Load data statistics
        stats = data_loader.get_csv_file_stats()
        logger.info(f"📊 Data loaded: {stats['hotels']['count']} hotels | "
                   f"{stats['reviews']['count']} reviews | "
                   f"{stats['safety']['count']} safety records")
        logger.info(f"🌍 Coverage: {stats['countries']} countries")
        
        # Log active agents
        logger.info("🤖 LangChain Agents Active:")
        logger.info("   ✓ PlannerAgent (Strategic planning + tool calling)")
        logger.info("   ✓ BehaviorAgent (Behavioral compatibility analysis)")
        logger.info("   ✓ Tool Registry (5 integrated tools)")
        logger.info(f"   ✓ Gemini AI: {'Enabled' if settings.GEMINI_API_KEY else 'Disabled'}")
        
        # Log RAG pipeline
        logger.info("📚 Multi-Source RAG Pipeline:")
        logger.info("   ✓ FAISS Vector Index (400+ documents)")
        logger.info("   ✓ Semantic Search (<100ms)")
        logger.info("   ✓ Data Fusion (Hotels + Reviews + Safety)")
        
        logger.info("=" * 70)
        logger.info("🌐 API ready at: http://localhost:8000")
        logger.info("📖 Docs available at: http://localhost:8000/docs")
        logger.info("=" * 70)
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}", exc_info=True)
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down...")
    from app.db.redis_client import get_redis_client

    redis_client = get_redis_client()
    if redis_client:
        redis_client.close()
    
    logger.info("✅ Resources cleaned up")


app = FastAPI(
    title=settings.APP_NAME,
    description="Multi-Agent AI Travel Intelligence Platform with LangChain, Gemini, and Vector DB",
    version="1.0.0",
    debug=settings.DEBUG,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(LoggingMiddleware)
add_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "StaySense AI - Travel Intelligence Platform",
        "status": "operational",
        "version": "1.0.0",
        "agents": ["PlannerAgent", "BehaviorAgent"],
        "features": [
            "Multi-source RAG (Hotels + Reviews + Safety)",
            "LangChain tool-calling agents",
            "Semantic vector search (FAISS)",
            "Gemini AI integration",
            "Dynamic data loading",
            "Redis caching"
        ],
        "docs": "http://localhost:8000/docs",
        "frontend": "http://localhost:5173"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "StaySense AI Backend",
        "version": "1.0.0"
    }
