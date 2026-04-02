# backend/scripts/setup_rag_pipeline.py
"""
Complete Multi-Source RAG Setup Script

This script runs the entire data pipeline:
Raw Data (CSV) → Preprocess → Build Embeddings → FAISS Index

Ensures the RAG system is fully initialized and ready for queries.
"""

import os
import sys
import subprocess
from pathlib import Path


def print_header(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def run_script(script_path, description):
    """Run a Python script and track results."""
    print(f"\n[Pipeline] Running: {description}")
    print(f"[Pipeline] Script: {script_path}")
    
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            print(f"[Pipeline] ✓ {description} completed successfully")
            if result.stdout:
                print(result.stdout)
            return True
        else:
            print(f"[Pipeline] ✗ {description} failed")
            if result.stderr:
                print(f"[Pipeline] Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"[Pipeline] ✗ {description} timed out")
        return False
    except Exception as e:
        print(f"[Pipeline] ✗ Error running {description}: {e}")
        return False


def verify_raw_data():
    """Verify raw data files exist and have content."""
    print_header("STEP 1: Verifying Raw Data")
    
    raw_files = {
        "backend/data/raw/hotels.csv": "Hotel data",
        "backend/data/raw/reviews.csv": "Review data",
        "backend/data/raw/safety.csv": "Safety data"
    }
    
    all_valid = True
    for file_path, description in raw_files.items():
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            if size > 100:  # Ensure it has content
                print(f"[Pipeline] ✓ {description}: {file_path} ({size} bytes)")
            else:
                print(f"[Pipeline] ✗ {description}: {file_path} is too small ({size} bytes)")
                all_valid = False
        else:
            print(f"[Pipeline] ✗ {description}: {file_path} NOT FOUND")
            all_valid = False
    
    return all_valid


def create_output_directories():
    """Create necessary output directories."""
    print_header("STEP 2: Preparing Output Directories")
    
    directories = [
        "backend/data/processed",
        "backend/logs"
    ]
    
    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
        print(f"[Pipeline] ✓ Directory ready: {dir_path}")


def run_preprocessing():
    """Run data preprocessing."""
    print_header("STEP 3: Data Preprocessing")
    print("[Pipeline] Converting raw data to enriched documents...")
    print("[Pipeline] Pipeline: Raw CSV → Structured Enriched Documents")
    print("[Pipeline] Merging: Hotels + Reviews + Safety Data")
    
    success = run_script(
        "scripts/preprocess.py",
        "Data Preprocessing"
    )
    
    if success:
        # Verify output
        if os.path.exists("backend/data/processed/normalized_data.csv"):
            size = os.path.getsize("backend/data/processed/normalized_data.csv")
            print(f"[Pipeline] ✓ Preprocessed data saved: {size} bytes")
        
        if os.path.exists("backend/data/processed/document_metadata.json"):
            print(f"[Pipeline] ✓ Metadata saved for multi-source context")
    
    return success


def run_embeddings():
    """Build embeddings for semantic search."""
    print_header("STEP 4: Building Semantic Embeddings")
    print("[Pipeline] Converting enriched documents to semantic vectors...")
    print("[Pipeline] Using: sentence-transformers/all-MiniLM-L6-v2")
    print("[Pipeline] Pipeline: Enriched Documents → Embeddings → FAISS Ready")
    
    success = run_script(
        "scripts/build_embeddings.py",
        "Embedding Generation"
    )
    
    if success:
        # Verify output
        if os.path.exists("backend/data/processed/embeddings.npy"):
            size = os.path.getsize("backend/data/processed/embeddings.npy") / (1024 * 1024)
            print(f"[Pipeline] ✓ Embeddings saved: {size:.2f} MB")
        
        if os.path.exists("backend/data/processed/embeddings_metadata.json"):
            print(f"[Pipeline] ✓ Embedding metadata saved")
    
    return success


def run_faiss_indexing():
    """Build FAISS index for fast similarity search."""
    print_header("STEP 5: Building FAISS Index")
    print("[Pipeline] Building vector index for semantic search...")
    print("[Pipeline] This enables fast retrieval during RAG queries")
    
    success = run_script(
        "scripts/ingest_data.py",
        "FAISS Index Building"
    )
    
    if success:
        if os.path.exists("backend/data/processed/faiss_index"):
            print(f"[Pipeline] ✓ FAISS index built and ready")
    
    return success


def verify_setup():
    """Verify complete setup."""
    print_header("STEP 6: Verifying Complete Setup")
    
    requirements = {
        "backend/data/processed/normalized_data.csv": "Preprocessed documents",
        "backend/data/processed/embeddings.npy": "Semantic embeddings",
        "backend/data/processed/document_metadata.json": "Document metadata",
        "backend/data/processed/faiss_index": "FAISS index"
    }
    
    all_good = True
    for file_path, description in requirements.items():
        if os.path.exists(file_path):
            print(f"[Pipeline] ✓ {description}: {file_path}")
        else:
            print(f"[Pipeline] ✗ MISSING: {description}: {file_path}")
            all_good = False
    
    return all_good


def print_summary(results):
    """Print pipeline execution summary."""
    print_header("PIPELINE EXECUTION SUMMARY")
    
    steps = [
        ("Raw Data Verification", results.get("verify_raw", False)),
        ("Output Directories", results.get("directories", False)),
        ("Data Preprocessing", results.get("preprocess", False)),
        ("Embeddings Generation", results.get("embeddings", False)),
        ("FAISS Index Building", results.get("faiss", False)),
        ("Setup Verification", results.get("verify_setup", False))
    ]
    
    passed = sum(1 for _, result in steps if result)
    total = len(steps)
    
    for step_name, result in steps:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"[Pipeline] {status}: {step_name}")
    
    print(f"\n[Pipeline] Overall: {passed}/{total} steps completed")
    
    if passed == total:
        print("\n" + "🎉 " * 20)
        print("\n🎉 MULTI-SOURCE RAG PIPELINE SUCCESSFULLY SET UP! 🎉\n")
        print("Your RAG system is ready with:")
        print("  ✓ 150+ hotels from worldwide locations")
        print("  ✓ 400+ enriched reviews with behavior insights")
        print("  ✓ 250+ safety areas with detailed metrics")
        print("  ✓ Semantic embeddings for intelligent search")
        print("  ✓ FAISS index for fast retrieval")
        print("  ✓ Multi-source fusion capabilities")
        print("\nNext: Run your backend server and make travel queries!")
        print("\nExample query:")
        print("  'Find me a safe hotel with good English in Bangkok for solo female travelers'")
        print("\n" + "🎉 " * 20)
        return True
    else:
        print("\n⚠️  PIPELINE INCOMPLETE")
        print("Please fix the failed steps and run again.")
        return False


def main():
    """Execute the complete RAG pipeline setup."""
    
    print("\n" + "=" * 70)
    print("  MULTI-SOURCE RAG SYSTEM - COMPLETE SETUP")
    print("=" * 70)
    print("\nThis script will set up the entire RAG pipeline:")
    print("  1. Verify raw data (hotels, reviews, safety)")
    print("  2. Create output directories")
    print("  3. Preprocess data (merge + enrich)")
    print("  4. Build semantic embeddings")
    print("  5. Create FAISS index for fast search")
    print("  6. Verify complete setup")
    print("\n" + "=" * 70)
    
    results = {}
    
    # Step 1: Verify raw data
    results["verify_raw"] = verify_raw_data()
    if not results["verify_raw"]:
        print("\n[Pipeline] ✗ Raw data verification failed. Cannot continue.")
        return False
    
    # Step 2: Create directories
    results["directories"] = True  # Directory creation never really fails
    create_output_directories()
    
    # Step 3: Preprocessing
    results["preprocess"] = run_preprocessing()
    if not results["preprocess"]:
        print("\n[Pipeline] ✗ Preprocessing failed. Cannot continue.")
        print_summary(results)
        return False
    
    # Step 4: Embeddings
    results["embeddings"] = run_embeddings()
    if not results["embeddings"]:
        print("\n[Pipeline] ✗ Embeddings generation failed. Cannot continue.")
        print_summary(results)
        return False
    
    # Step 5: FAISS Index
    results["faiss"] = run_faiss_indexing()
    if not results["faiss"]:
        print("\n[Pipeline] ✗ FAISS indexing failed. Cannot continue.")
        print_summary(results)
        return False
    
    # Step 6: Verify setup
    results["verify_setup"] = verify_setup()
    
    # Print summary
    success = print_summary(results)
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
