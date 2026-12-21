# 🥭 MANDI — AI-Powered Purchasing Manager for Indian F&B

**MANDI** (inspired by South Asia's wholesale agricultural markets) is an AI-powered procurement, invoice-audit, and supplier-negotiation copilot built for small-to-medium food businesses in India—specialty cafés, bakeries, cloud kitchens, and independent restaurants.

> **Prototype Preview:** The working Phase 1 MVP (FastAPI backend + Next.js dashboard) is live on the [`Mandi-preview-1`](../../tree/Mandi-preview-1) branch.

---

## Why MANDI?

Small food businesses lose 5–12% of their margins to:
- **Opaque supplier pricing** across fragmented local distributors.
- **Messy wholesale units** (`peti`, `bori`, `15L tin`, `500g x 20`) that make apples-to-apples comparison hard.
- **Billing & GST math errors** buried in paper bills and WhatsApp PDFs.
- **Reactive ordering** without connecting ingredient price changes to menu/recipe margins.

---

## Core Capabilities

- **2-Minute Invoice Audit:** Upload a vendor bill photo/PDF (or run a sample Indian café/bakery bill) to extract line items, verify math/GST totals, and flag overpriced SKUs immediately.
- **Indian SKU & Unit Normalization:** Converts local pack formats (`500g x 20`, `15L tin`, `bori (50kg)`, `peti (20kg)`) into standardized base units (`kg`, `L`, `unit`) and canonical ingredients.
- **1-Tap WhatsApp Counter-Offer Copilot:** Drafts polite, context-aware negotiation messages (`Professional`, `Warm`, or `Hinglish`) with exact target rates and a `wa.me` deep link.
- **Roadmap (Phase 2–3):** Neighborhood Group Purchasing (GPO) pools, Petpooja/Posist & TallyPrime/Zoho Books integrations, dynamic recipe costing, and shelf-life/waste analytics.

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | Next.js (App Router, TypeScript), Tailwind CSS, Lucide Icons |
| **Backend & AI** | Python 3.12+, FastAPI, Pydantic, Gemini Multimodal API (`google-genai`) |
| **Database** | SQLite (zero-setup local dev) / PostgreSQL + TimescaleDB + `pgvector` (production) |
| **Testing** | `pytest` (API & unit normalization), `next build` (frontend) |

---

## Quick Start (on `Mandi-preview-1`)

```bash
git checkout Mandi-preview-1
```

### 1. Start the FastAPI Backend
```powershell
cd api
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```
*(Optional: set `GEMINI_API_KEY` in `.env` to enable live image/PDF invoice OCR; sample demo audits work out-of-the-box without a key.)*

Run backend tests:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### 2. Start the Next.js Frontend
```powershell
cd web
npm install
npm run dev
```
Open `http://localhost:3000`.
