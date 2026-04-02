@echo off
REM ========================================
REM  StaySense AI - Complete System Starter
REM ========================================
echo.
echo =========================================
echo   StaySense AI - Complete System
echo =========================================
echo.
echo Starting complete pipeline:
echo   1. Data ingestion from CSV
echo   2. Preprocessing and enrichment
echo   3. Semantic embeddings
echo   4. FAISS vector indexing
echo   5. LangChain agent initialization
echo   6. FastAPI server startup
echo.

REM Check if virtual environment exists
if not exist .venv (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

cd backend

REM Install dependencies
echo Installing dependencies...
pip install -q -r requirements.txt 2>nul

REM Run the complete system
echo.
echo Starting system...
echo.
python run_complete_system.py

pause
