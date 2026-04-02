#!/bin/bash
# StaySense AI - Setup and Start Script (Linux/macOS)
# Automatically sets up backend, frontend, and starts both services

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

echo -e "${BLUE}======================================${NC}"
echo -e "${BLUE}  StaySense AI - Complete Setup${NC}"
echo -e "${BLUE}======================================${NC}"
echo ""

# ==================== Backend Setup ====================
echo -e "${YELLOW}Step 1: Setting up Backend...${NC}"
cd "$SCRIPT_DIR/backend"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
source .venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Run RAG pipeline setup
echo -e "${YELLOW}Step 2: Building RAG Pipeline...${NC}"
python scripts/setup_rag_pipeline.py

echo -e "${GREEN}✓ Backend setup complete${NC}"
echo ""

# ==================== Frontend Setup ====================
echo -e "${YELLOW}Step 3: Setting up Frontend...${NC}"
cd "$SCRIPT_DIR/frontend"

if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

echo -e "${GREEN}✓ Frontend setup complete${NC}"
echo ""

# ==================== Start Services ====================
echo -e "${YELLOW}Step 4: Starting Services...${NC}"
echo ""

# Start Backend
echo -e "${BLUE}Starting Backend Server...${NC}"
cd "$SCRIPT_DIR/backend"
source .venv/bin/activate
python main.py &
BACKEND_PID=$!
echo -e "${GREEN}✓ Backend started (PID: $BACKEND_PID)${NC}"
echo "  API: http://localhost:8000"
echo "  Docs: http://localhost:8000/docs"
echo ""

# Wait for backend to start
sleep 2

# Start Frontend
echo -e "${BLUE}Starting Frontend Development Server...${NC}"
cd "$SCRIPT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!
echo -e "${GREEN}✓ Frontend started (PID: $FRONTEND_PID)${NC}"
echo "  URL: http://localhost:5173"
echo ""

# ==================== Summary ====================
echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}  Setup Complete! Services Running${NC}"
echo -e "${GREEN}======================================${NC}"
echo ""
echo -e "${BLUE}📍 Access Points:${NC}"
echo "  Frontend: http://localhost:5173"
echo "  Backend API: http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo -e "${BLUE}📚 Documentation:${NC}"
echo "  Quick Start: ./backend/QUICK_START_RAG.md"
echo "  Architecture: ./backend/RAG_SYSTEM_ARCHITECTURE.md"
echo "  Deployment: ./PRODUCTION_DEPLOYMENT.md"
echo ""
echo -e "${BLUE}🛑 To stop services:${NC}"
echo "  kill $BACKEND_PID  # Stop backend"
echo "  kill $FRONTEND_PID # Stop frontend"
echo ""
echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"

# Keep script running
wait $BACKEND_PID $FRONTEND_PID
