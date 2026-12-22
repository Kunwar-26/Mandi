# MANDI — AI Purchasing Manager for Small Food Businesses

**MANDI** is an AI-powered procurement, invoice intelligence, and negotiation copilot built for small-to-medium Indian food businesses—cafés, bakeries, independent and small-chain restaurants, cloud kitchens, and caterers.

Snap or upload a photo/PDF of any supplier bill: MANDI extracts line items, normalizes local wholesale units (`peti`, `bori`, `tin`, `kg`, `L`, `qtl`) into `₹/kg` and `₹/L`, flags price creep against historical benchmarks, and drafts 1-tap WhatsApp or email counter-offers for owner approval.

---

## Key Capabilities

### Procurement & Invoice Intelligence
- **Instant Invoice Audit:** Multimodal OCR (`gemini-4-hydrogen` with automatic fallback to `gemini-3.5-flash-lite` / `gemini-3.1-flash-lite`) parses rotated, crinkled, or handwritten bills (JPG, PNG, WebP, PDF).
- **SKU & Unit Normalization:** Converts mixed vendor descriptions (e.g., `"Amul Btr 500g x 20"`, `"Fortune Oil 15L Tin"`, `"Nashik Onion Bori 50kg"`) into canonical ingredients and base-unit rates (`₹/kg`, `₹/L`, `₹/pcs`).
- **1-Tap Counter-Offer Copilot:** Generates `polite`, `firm`, or `urgent` WhatsApp and email drafts using your outlet's past rates—always human-in-the-loop before sending.
- **Purchase Orders & Supplier Scorecard:** Create WhatsApp-ready POs, track lifecycle (`draft` → `sent` → `confirmed` → `received`), and score vendors on reliability, price variance, GSTIN/FSSAI, and credit terms.
- **Audited Bill History:** Persists invoices, normalized line items, and `price_history` in Supabase PostgreSQL.

### Cost Control & Integrations
- **3-Way PO-to-Invoice Matching:** Compares Purchase Order ↔ Kitchen Received Quantity ↔ Supplier Bill to catch short-shipments and rate mismatches before payment.
- **Dynamic Recipe Costing:** Recalculates dish ingredient costs, food-cost %, and gross margins automatically as ingredient rates move.
- **Neighborhood Group Purchasing (GPO):** Pools staple demand (oil, butter, onions) across nearby outlets to unlock bulk distributor pricing.
- **POS Smart Reorder:** Syncs daily dish sales (Petpooja-compatible) through recipe BOMs minus current stock to suggest reorder quantities.
- **Accounting Export & WhatsApp Webhook:** Exports approved bills as **TallyPrime XML** purchase vouchers or **Zoho Books CSV**, and includes a Meta WhatsApp Business API webhook (`GET/POST /api/v1/webhooks/whatsapp`).

### Kitchen Intelligence
- **Shelf-Life & Expiry Alerts:** Tracks perishable stock batches by days remaining with FIFO and prep recommendations.
- **Waste-to-Order Analytics:** Correlates 30-day kitchen waste against purchased volume and recommends PO cuts.
- **Seasonal Price Forecasting:** Displays 7-month historical and projected wholesale price trends with `stock_up`, `lock_rate`, or `buy_spot` guidance.

### Auth & Multi-Outlet Isolation
- **Supabase Auth (`/login`):** Email/password sign-in and sign-up with Bearer JWT verification in FastAPI (`get_current_outlet_id`) isolating each outlet's vendors, invoices, POs, recipes, and stock batches (plus an anonymous demo mode).

---

## Repository Structure

```text
mandi/
├── backend/                  # FastAPI (Python 3.12+) API, OCR, normalizer, integrations
│   ├── app/
│   │   ├── api/v1/           # invoices, vendors, purchase_orders, phase2, phase3, integrations
│   │   ├── core/             # config, Supabase client, JWT auth
│   │   ├── schemas/          # Pydantic request/response models
│   │   └── services/         # OCR, normalizer, audit, repository, phase2, phase3, integrations
│   ├── tests/                # pytest suite (22 tests)
│   └── Dockerfile
├── frontend/                 # Next.js 16 (TypeScript) landing page (/), workspace (/dashboard), auth (/login)
│   ├── public/assets/        # Landing page design system assets
│   └── src/app/
├── supabase/migrations/      # PostgreSQL migrations (0001 → 0004)
├── docker-compose.yml        # Backend container setup
├── PROJECT.md                # Product & architecture spec
└── README.md
```

---

## Local Setup

### 1. Database (Supabase / PostgreSQL)
Apply the migrations in `supabase/migrations/` in order (`0001_initial_schema.sql` → `0004_auth_outlets.sql`) in your Supabase SQL Editor or via Supabase CLI.

### 2. Backend (`backend/`)
```bash
cd backend
cp .env.example .env
# Add GEMINI_API_KEY, SUPABASE_URL, and SUPABASE_SERVICE_ROLE_KEY in .env
uv sync
uv run uvicorn app.main:app --reload --port 8000
```
*(Without `SUPABASE_*` keys, the backend falls back to an in-memory store for local demos; without `GEMINI_API_KEY`, use the sample bill audit button.)*

### 3. Frontend (`frontend/`)
```bash
cd frontend
cp .env.local.example .env.local
# Set NEXT_PUBLIC_API_URL, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY
npm install
npm run dev
```

Open:
- `http://localhost:3000/` — Product landing page
- `http://localhost:3000/dashboard` — 9-tab purchasing workspace
- `http://localhost:3000/login` — Outlet sign-in / sign-up

### Docker (Backend)
```bash
docker compose up --build
```

---

## Verification

```bash
# Backend tests & linter
cd backend && uv run pytest && uv run ruff check .

# Frontend typecheck & production build
cd frontend && npm run build
```
