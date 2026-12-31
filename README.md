# ERP Platform

Docs: `docs/`. Status: `docs/05-implementation-checklist.md`.

## Run locally (SQLite, no Docker)
Backend: `cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements-dev.txt; .venv\Scripts\python -m uvicorn app.main:app --port 8000` (API docs at /api/v1/docs)
Frontend: `cd frontend; npm install; npm run dev` (http://localhost:5173, proxies /api)
Tests: `cd backend; .venv\Scripts\python -m pytest`
