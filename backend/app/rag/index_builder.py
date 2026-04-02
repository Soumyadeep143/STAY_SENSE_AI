# backend/app/rag/index_builder.py

import pandas as pd
from app.rag.retriever import index_documents


def build_index():
    df = pd.read_csv("backend/data/processed/normalized_data.csv")

    docs = df.astype(str).agg(" ".join, axis=1).tolist()

    index_documents(docs)

    print("FAISS index built successfully")