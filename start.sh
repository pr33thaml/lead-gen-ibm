#!/usr/bin/env bash
cd "$(dirname "$0")"
source .venv/bin/activate 2>/dev/null || { python3 -m venv .venv && source .venv/bin/activate && pip install -q -r requirements.txt; }
echo ""
echo "  Lead Intel → http://localhost:8080"
echo "  (NOT Streamlit — close anything on :8501)"
echo ""
exec uvicorn server:app --reload --port 8080
