#!/bin/bash
# ========================================
# StaySense AI - Complete System Starter
# ========================================

echo ""
echo "========================================="
echo "   StaySense AI - Complete System"
echo "========================================="
echo ""
echo "Starting complete pipeline:"
echo "  1. Data ingestion from CSV"
echo "  2. Preprocessing and enrichment"
echo "  3. Semantic embeddings"
echo "  4. FAISS vector indexing"
echo "  5. LangChain agent initialization"
echo "  6. FastAPI server startup"
echo ""

cd backend

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt 2>/dev/null

# Run the complete system
echo ""
echo "Starting system..."
echo ""
python3 run_complete_system.py
