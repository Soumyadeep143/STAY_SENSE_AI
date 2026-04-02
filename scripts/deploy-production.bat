@echo off
REM Production Deployment Script for StaySense AI (Windows)
REM Sets up the complete system for production

echo ==================================
echo.
echo 🚀 StaySense AI - Production Setup (Windows)
echo.
echo ==================================

setlocal enabledelayedexpansion

REM Check prerequisites
echo.
echo 📋 Checking prerequisites...

python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found
    exit /b 1
)

node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js not found
    exit /b 1
)

echo ✅ Prerequisites checked

REM Setup Backend
echo.
echo 📦 Setting up Backend...

cd backend

REM Create virtual environment
if not exist ".venv" (
    python -m venv .venv
    echo ✅ Virtual environment created
)

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Install dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt
echo ✅ Backend dependencies installed

REM Setup RAG pipeline
echo.
echo 🔄 Setting up RAG Pipeline...
python scripts\setup_rag_pipeline.py

echo ✅ Backend setup complete

REM Setup Frontend
echo.
echo 🎨 Setting up Frontend...

cd ..\frontend

REM Install dependencies
call npm install
echo ✅ Frontend dependencies installed

REM Build for production
call npm run build
echo ✅ Frontend built

REM Return to root
cd ..

REM Create necessary directories
echo.
echo 📁 Creating directories...

if not exist "backend\data\raw" mkdir backend\data\raw
if not exist "backend\data\processed" mkdir backend\data\processed
if not exist "backend\data\embeddings" mkdir backend\data\embeddings
if not exist "backend\logs" mkdir backend\logs

echo ✅ Directories created

REM Generate production environment file
echo.
echo ⚙️  Configuring environment...

if not exist ".env.production.local" (
    echo 📝 Creating .env.production.local
    copy .env.production .env.production.local
    echo ⚠️  Update .env.production.local with your settings!
) else (
    echo ✅ .env.production.local already exists
)

REM Summary
echo.
echo ==================================
echo ✅ Production Setup Complete!
echo ==================================
echo.

echo 📋 Next Steps:
echo 1. Update .env.production.local with your configuration
echo 2. Start the backend:
echo    cd backend
echo    .venv\Scripts\activate.bat
echo    gunicorn -w 4 -b 0.0.0.0:8000 app.main:app
echo 3. Start the frontend (in another terminal):
echo    cd frontend
echo    npm run dev
echo 4. Access at http://localhost:5173
echo.
echo 📚 Documentation:
echo    - Backend: backend\QUICK_START_RAG.md
echo    - Architecture: backend\RAG_SYSTEM_ARCHITECTURE.md
echo.

pause
