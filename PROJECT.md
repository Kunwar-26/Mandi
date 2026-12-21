# MANDI — AI-Powered Purchasing Manager for Small Food Businesses

Procurement, invoice intelligence, and negotiation copilot for small-to-medium food businesses (cafés, bakeries, independent/small-chain restaurants, cloud kitchens, caterers, and small food processors).

*(Note: [CLAUDE.md](CLAUDE.md) holds the earlier Nov 2026 Startup Buildathon voice-calling pitch; this file reflects the current product and engineering spec.)*

## 1. Core Value Proposition
Small food businesses lose 5–12% of margin to opaque pricing, reactive buying, messy WhatsApp/paper documentation, and inventory/margin drift.

MANDI solves this by:
- **Assisting Negotiations (Human-in-the-Loop):** Benchmarking quotes against historical/regional data, flagging price creep, and drafting 1-tap WhatsApp/email counter-offers for owner approval—plus pooling nearby buyer demand for Group Purchasing (GPO) discounts.
- **Digitizing WhatsApp-First Workflows:** Turning invoice photos, PDFs, and chat orders into normalized SKUs, structured Purchase Orders (POs), and 3-way matched bills.
- **Food-Specific Cost Intelligence:** Linking live ingredient prices to dynamic recipe costing, shelf-life/expiry alerts, and waste-to-order analytics.

## 2. Core User Journey (Day-1 GTM Hook → Ongoing Loop)
1. **2-Minute Onboarding:** User snaps/uploads 2–3 recent vendor invoices (photo/PDF) or connects POS/accounting.
2. **Instant Cost Audit:** OCR + SKU/unit normalization (`peti`, `bori`, `tin`, `kg`, `L`, GST/HSN) spots price creep and above-market rates.
3. **Negotiation & Pooling:** MANDI drafts a 1-tap WhatsApp/email counter-offer (or offers a local GPO rate) for owner approval.
4. **Execution & Tracking:** Dispatches POs via WhatsApp Business API / email, tracks delivery quality, and 3-way matches incoming invoices.
5. **Continuous Optimization:** Updates recipe margins in real time and delivers weekly savings, vendor reliability, and waste reports.

## 3. Technical Architecture
- **Frontend:** Responsive Web Dashboard (owners/managers) + lightweight Mobile App / PWA (kitchen staff receiving deliveries & snapping invoices).
- **Backend:** Python modular services (**FastAPI**) handling ingestion, OCR pipelines, matching, and integrations.
- **AI/ML Core:**
  - *Vision + LLM Extraction:* Invoice/receipt OCR and structured line-item extraction.
  - *SKU & Unit Resolution Engine:* Entity resolution mapping messy vendor descriptions (e.g., `"Amul Btr 500g x 20"`) and local units (`peti`, `bori`, `tin`) to canonical ingredient SKUs and base units.
  - *Negotiation & Drafting Copilot:* Benchmarking summaries and tone-calibrated WhatsApp/email counter-offer drafts.
  - *Demand & Price Forecasting:* Time-series models (Prophet / LightGBM) over purchase history and public wholesale indices.
- **Database:** **PostgreSQL** (transactional: POs, invoices, vendors, recipes) + **TimescaleDB** (historical pricing & index tracking).
- **Integrations:**
  - *Messaging:* WhatsApp Business API, Email (SMTP/IMAP).
  - *POS:* Petpooja, Posist, UrbanPiper, Square.
  - *Accounting & Compliance:* TallyPrime, Zoho Books, QuickBooks, GSTIN/HSN validation, UPI/NEFT tracking, FSSAI/COA compliance.

## 4. Phased Roadmap
- **Phase 1 (Months 1–3) — Digitize & Prove Value:**
  - Photo/PDF invoice OCR + SKU & unit normalization.
  - **Instant Invoice Audit + 1-Tap Counter-Offer Drafts** (Day-1 GTM demo).
  - WhatsApp/email PO dispatch + basic supplier quality/price scorecarding.
- **Phase 2 (Months 4–6) — Automate & Connect:**
  - POS (Petpooja, Posist) & accounting (TallyPrime, Zoho Books) integrations.
  - 3-way PO-to-invoice matching (with GST/HSN checks) + dynamic recipe costing.
  - Neighborhood Group Purchasing (GPO) pools for top 10 staple SKUs in one pilot city.
- **Phase 3 (Months 7–12) — Predict & Scale:**
  - Shelf-life/expiry alerts, waste-to-order analytics, seasonal price forecasting.
  - Multi-location chain controls, role-based approvals, regional vendor marketplace.

## 5. Business Model (India-Specific)
- **Phase 1:** Low-Base SaaS — Free (1 outlet, 25 bills/mo), Growth (₹999–₹1,499/mo/outlet), Pro (₹2,999/mo/outlet).
- **Phase 2+:** Layer in GPO supplier rebates (1.5–3% on pooled staples) once neighborhood density is established.
