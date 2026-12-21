# MANDI

AI-powered purchasing manager and procurement copilot for small food businesses.

## Structure
- `backend/` — FastAPI (Python) API, OCR/LLM extraction, SKU normalization, and negotiation copilot
- `frontend/` — Next.js (TypeScript) owner dashboard & kitchen PWA
- `supabase/migrations/` — PostgreSQL schema

## Local Setup

### 1. Backend
```bash
cd backend
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload
```

### 2. Frontend
```bash
cd frontend
cp .env.local.example .env.local
npm install
npm run dev
```

### 3. Database
Run `supabase/migrations/0001_initial_schema.sql` in your Supabase SQL Editor (or via `supabase db push`).
