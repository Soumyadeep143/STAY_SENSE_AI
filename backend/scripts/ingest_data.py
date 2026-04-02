# backend/scripts/ingest_data.py

import numpy as np
import faiss
from app.core.config import settings

def ingest():
    embeddings = np.load("backend/data/processed/embeddings.npy")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)

    index.add(embeddings)

    faiss.write_index(index, settings.FAISS_INDEX_PATH)

    print("FAISS index built!")


if __name__ == "__main__":
    ingest()