import faiss
import numpy as np
import os
from app.core.config import settings

DIMENSION = 384  # MiniLM

_index = None


def load_index():
    global _index

    if _index is None:
        if os.path.exists(settings.FAISS_INDEX_PATH):
            _index = faiss.read_index(settings.FAISS_INDEX_PATH)
        else:
            _index = faiss.IndexFlatL2(DIMENSION)

    return _index


def add_embeddings(vectors):
    index = load_index()
    vectors = np.array(vectors).astype("float32")

    if vectors.shape[1] != DIMENSION:
        raise ValueError("Embedding dimension mismatch")

    index.add(vectors)


def search(query_vector, k=5):
    index = load_index()
    query_vector = np.array([query_vector]).astype("float32")

    D, I = index.search(query_vector, k)
    return I[0]