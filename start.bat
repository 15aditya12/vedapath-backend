@echo off
REM VedaPath Backend — Windows Quick Start
cd /d "%~dp0"

echo 🕉️  VedaPath Backend
echo ──────────────────────────────

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installing dependencies...
pip install -q -r requirements.txt

echo Starting FastAPI on http://localhost:8000
echo API docs → http://localhost:8000/docs
echo ──────────────────────────────
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
