#!/bin/bash
# Simple script to start frontend and backend

# Start backend
echo "Starting backend server..."
cd "C:\Users\dell\stay-sense-ai\backend"
C:\Users\dell\stay-sense-ai\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 2

# Start frontend
echo "Starting frontend dev server..."
cd "C:\Users\dell\stay-sense-ai\frontend"
npm run dev

# Cleanup on exit
trap "kill $BACKEND_PID" EXIT
