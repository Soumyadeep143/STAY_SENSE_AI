@echo off
REM StaySense AI - Setup and Start Script (Windows)
REM Automatically sets up backend, frontend, and starts both services

setlocal enabledelayedexpansion

cls
echo.
echo ======================================
echo   StaySense AI - Complete Setup
echo ======================================
echo.

REM Get script directory
set "SCRIPT_DIR=%~dp0"

REM ==================== Backend Setup ====================
echo [Step 1] Setting up Backend...
cd /d "%SCRIPT_DIR%backend"

REM Create virtual environment if it doesn't exist
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Upgrade pip
python -m pip install --upgrade pip

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Run RAG pipeline setup
echo [Step 2] Building RAG Pipeline...
python scripts/setup_rag_pipeline.py

echo [OK] Backend setup complete
echo.

REM ==================== Frontend Setup ====================
echo [Step 3] Setting up Frontend...
cd /d "%SCRIPT_DIR%frontend"

if not exist "node_modules" (
    echo Installing frontend dependencies...
    call npm install
)

echo [OK] Frontend setup complete
echo.

REM ==================== Start Services ====================
echo [Step 4] Starting Services...
echo.

REM Start Backend in new window
echo [Starting] Backend Server...
cd /d "%SCRIPT_DIR%backend"
start "StaySense Backend" cmd /k ".venv\Scripts\activate.bat && python main.py"
echo [OK] Backend started
echo   API: http://localhost:8000
echo   Docs: http://localhost:8000/docs
echo.

REM Wait for backend to start
timeout /t 2 /nobreak

REM Start Frontend in new window
echo [Starting] Frontend Development Server...
cd /d "%SCRIPT_DIR%frontend"
start "StaySense Frontend" cmd /k "npm run dev"
echo [OK] Frontend started
echo   URL: http://localhost:5173
echo.

REM ==================== Summary ====================
cls
echo.
echo ======================================
echo   Setup Complete! Services Running
echo ======================================
echo.
echo [INFO] Access Points:
echo   Frontend: http://localhost:5173
echo   Backend API: http://localhost:8000
echo   API Docs: http://localhost:8000/docs
echo.
echo [INFO] Documentation:
echo   Quick Start: .\backend\QUICK_START_RAG.md
echo   Architecture: .\backend\RAG_SYSTEM_ARCHITECTURE.md
echo   Deployment: .\PRODUCTION_DEPLOYMENT.md
echo.
echo [INFO] Services running in separate windows
echo   Close any window to stop that service
echo.
pause
