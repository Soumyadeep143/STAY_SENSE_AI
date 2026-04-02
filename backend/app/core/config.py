import os
from dotenv import load_dotenv

load_dotenv()

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # backend/

class Settings:
    # App
    APP_NAME = "StaySense AI"
    DEBUG = os.getenv("DEBUG", "False") == "True"

    # Google APIs / Gemini
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "") or GOOGLE_API_KEY  # Use GEMINI_API_KEY or fall back to GOOGLE_API_KEY
    GOOGLE_APPLICATION_CREDENTIALS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # RAG
    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    # Redis
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

    # CORS
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    # Paths
    DATA_PATH = str(BASE_DIR / "data")
    DATA_RAW_DIR = str(BASE_DIR / "data" / "raw")
    DATA_PROCESSED_DIR = str(BASE_DIR / "data" / "processed")
    FAISS_INDEX_PATH = str(BASE_DIR / "data" / "processed" / "faiss_index" / "index.bin")
    DOCUMENTS_METADATA_PATH = str(BASE_DIR / "data" / "processed" / "documents_metadata.json")
    DOCUMENTS_PATH = str(BASE_DIR / "data" / "processed" / "documents.pkl")


settings = Settings()


def get_settings():
    return settings
