#!/usr/bin/env bash
# VedaPath Backend — Quick Start
set -e

cd "$(dirname "$0")"

echo "🕉️  VedaPath Backend"
echo "──────────────────────────────"

# Create & activate venv if needed
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

# Install/update dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Start server
echo "Starting FastAPI on http://localhost:8000"
echo "API docs → http://localhost:8000/docs"
echo "──────────────────────────────"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
