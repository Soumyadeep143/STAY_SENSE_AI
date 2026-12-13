"""Standalone FAISS artifact operations for the legacy offline index builder.

Runtime text retrieval builds its own index from the exact indexed documents.
A standalone binary without a matching document manifest is never substituted.
"""
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings

DIMENSION = 384  # MiniLM
_index = None


def load_index():
    global _index
    if _index is None:
        path = Path(settings.FAISS_INDEX_PATH)
        if path.exists() and path.stat().st_size:
            candidate = faiss.read_index(str(path))
            if candidate.d != DIMENSION:
                raise ValueError('Unexpected FAISS dimension')
            _index = candidate
        else:
            _index = faiss.IndexFlatL2(DIMENSION)
    return _index


def add_embeddings(vectors):
    matrix = np.ascontiguousarray(vectors, dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[1] != DIMENSION or not np.isfinite(matrix).all():
        raise ValueError('Invalid embedding matrix')
    load_index().add(matrix)


def search(query_vector, k=5):
    index = load_index()
    if k < 1 or not index.ntotal:
        return np.array([], dtype=np.int64)
    query = np.ascontiguousarray([query_vector], dtype=np.float32)
    if query.shape != (1, index.d) or not np.isfinite(query).all():
        raise ValueError('Invalid query embedding')
    _, ids = index.search(query, min(k, index.ntotal))
    return ids[0][ids[0] >= 0]
