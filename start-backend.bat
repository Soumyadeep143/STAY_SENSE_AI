@echo off
REM Start StaySense AI Backend

echo Starting Backend API Server...
echo.

cd /d C:\Users\dell\stay-sense-ai\backend

REM Activate venv and run
call .venv\Scripts\activate.bat
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

pause
