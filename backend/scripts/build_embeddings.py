# backend/scripts/build_embeddings.py

import pandas as pd
import numpy as np
import os
from app.rag.embeddings import embed_texts

def build_embeddings():
    """
    Build embeddings for RAG multi-source documents.
    Converts enriched travel documents into semantic vectors for FAISS indexing.
    
    Pipeline:
    Processed Documents → Embedding Layer (Semantic Vectors) → FAISS Index
    """
    
    print("[Embeddings] Starting embedding generation...")
    
    # Check if normalized data exists
    if not os.path.exists("backend/data/processed/normalized_data.csv"):
        print("[Embeddings] ERROR: normalized_data.csv not found!")
        print("[Embeddings] SOLUTION: Run preprocess.py first")
        print("[Embeddings]   python backend/scripts/preprocess.py")
        return False
    
    # Load preprocessed documents
    print("[Embeddings] Loading processed documents...")
    df = pd.read_csv("backend/data/processed/normalized_data.csv")
    
    if df.empty:
        print("[Embeddings] ERROR: No documents found in normalized_data.csv")
        return False
    
    print(f"[Embeddings] Loaded {len(df)} enriched documents")
    
    # Extract text documents
    texts = df["combined"].tolist()
    
    # Validate
    non_empty_texts = [t for t in texts if t and len(t.strip()) > 0]
    print(f"[Embeddings] Valid documents: {len(non_empty_texts)}/{len(texts)}")
    
    if not non_empty_texts:
        print("[Embeddings] ERROR: No valid documents to embed")
        return False
    
    # Generate embeddings with progress tracking
    print("[Embeddings] Generating semantic embeddings...")
    print("[Embeddings] This may take a moment for large datasets...")
    
    try:
        embeddings = embed_texts(non_empty_texts)
        print(f"[Embeddings] ✓ Generated embeddings shape: {embeddings.shape}")
        print(f"[Embeddings] ✓ Embedding dimension: {embeddings.shape[1]}")
    except Exception as e:
        print(f"[Embeddings] ERROR during embedding generation: {e}")
        return False
    
    # Save embeddings as numpy array
    print("[Embeddings] Saving embeddings...")
    output_path = "backend/data/processed/embeddings.npy"
    
    try:
        np.save(output_path, embeddings)
        file_size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"[Embeddings] ✓ Saved to {output_path} ({file_size_mb:.2f} MB)")
    except Exception as e:
        print(f"[Embeddings] ERROR saving embeddings: {e}")
        return False
    
    # Save embedding metadata
    print("[Embeddings] Saving metadata...")
    metadata = {
        "num_documents": len(non_empty_texts),
        "embedding_dimension": embeddings.shape[1],
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "total_documents_processed": len(texts),
        "valid_documents": len(non_empty_texts),
        "source": "multi_source_rag_fusion"
    }
    
    import json
    with open("backend/data/processed/embeddings_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"[Embeddings] ✓ Saved metadata")
    
    print("[Embeddings] ✅ Embedding generation complete!")
    print(f"[Embeddings] Ready for FAISS indexing: {len(non_empty_texts)} semantic vectors")
    
    return True


if __name__ == "__main__":
    success = build_embeddings()
    exit(0 if success else 1)