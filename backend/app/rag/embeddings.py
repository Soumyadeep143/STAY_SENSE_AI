# backend/app/rag/embeddings.py

from sentence_transformers import SentenceTransformer
from app.core.config import settings

_model = None


def get_embedding_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def embed_texts(texts: list[str]):
    model = get_embedding_model()
    return model.encode(texts)