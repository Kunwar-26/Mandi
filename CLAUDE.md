# Mandi — Startup Buildathon India 2026

## Who
Madhav Monga, student at Zenith School of AI (Gurugram). Building AI automation / agent workflows. M5 Mac, 16 GB RAM.
Writing style: plain, human, understated. No corny lines. When asked to "remove" something from a draft, replace it rather than just delete it.

## Competition
Startup Buildathon India 2026 — Google x Hack2Skill (with Nasscom, Headstart). Registered, city: Delhi.
- Written application closes 13 Nov 2026 (idea, solution, architecture, pitch deck).
- Shortlist email by 18 Nov → 2-day City Buildathon (bring laptop) → Regional Showcase (23/25/27 Nov) → Grand Finale at Google Bengaluru (Dec). Top 10 win USD 5k cash + USD 5k Google AI/Cloud credits.
- Judged on: founder profile, product potential, market viability, technical architecture, use of Google AI & Cloud.
- Stage: idea, not incorporated, no live product. Never claim traction or pilots that don't exist.

## Product: Mandi
AI purchasing manager for small restaurants, cloud kitchens, caterers, canteens and kirana stores. Owner sends a requirement on WhatsApp ("20 kg onions, 2 cylinders, by 9 AM, budget ₹X") → Mandi calls the owner's own suppliers in parallel, negotiates by voice in Hindi/English using past rates and competing quotes → WhatsApp summary of best 3 offers + recordings → owner taps approve → Mandi confirms.

Guardrails: discloses it's an AI and asks recording consent on every call; only calls numbers on the owner's supplier list (no cold calling); never commits money without owner approval; every call recorded.

Pitch line: the purchasing manager India's small businesses can't afford — calls your suppliers every morning, haggles in Hindi, you just approve the best deal.

## Architecture (Google-first)
1. Input: WhatsApp Business API / web dashboard → webhook on Cloud Run.
2. Planning: Gemini (Vertex AI) parses order, reads price history from BigQuery, sets per-call strategy (opening ask, target, walk-away, fallbacks).
3. Calling: Pub/Sub / Cloud Tasks fan out one call per supplier via Exotel or Twilio; each call's audio streams to its own Gemini Live API session.
4. Shared live state: quotes written to Firestore as they arrive so other in-flight calls can use them.
5. Ranking: Gemini ranks by price, delivery time, supplier reliability → WhatsApp summary with approve button.
6. Close: confirmation call or WhatsApp to supplier; log to BigQuery. Recordings in Cloud Storage.

## Business model
₹1,499–₹3,999 per outlet/month by call volume; optional performance tier (share of savings vs own past prices); later, area-level wholesale price data from anonymised quotes.

## Market (sourced)
- Food services: ₹5.69 lakh crore FY24 → ₹7.76 lakh crore by FY28, 8.1% CAGR (NRAI India Food Services Report 2024).
- ~1.4 crore kirana stores, ~75–80% of FMCG sales (DigiDukaan coverage, Jun 2026).
- Don't invent overpayment % or time-spent figures; label them as hypotheses to validate.

## Status
- Registration done. Team "Turtle Ninjas", 2 members (teammate must be invited on Hack2Skill before submitting).
- Form field "What is the main problem…" answered (humanised version).
- Idea submission deck DONE: Mandi_Idea_Submission_Deck.pptx (official template: cover, problem, solution, architecture, Google AI tools, Google AI models, market/business model/roadmap, thank you). Export PDF (<5 MB) from PowerPoint/Google Slides so Google Sans Flex renders.
- Models named in deck: Gemini 3.8 Live (Live API), Gemini Pro + Flash (Vertex AI), Gemini 3.5 Transcribe. Tools: AI Studio, Antigravity, Agent Skills.
- Next: finish remaining form fields, submit before deadline tonight (13 Nov), then build the demo prototype (one live Gemini Live negotiation call triggered from WhatsApp).
- Do NOT submit the form on Madhav's behalf.

## Demo plan for City Buildathon
Live call on stage: Mandi phones a teammate playing a tough supplier and haggles in Hindi. Keep a recorded backup. Try to land one real pilot (college canteen supplier / local restaurant) before 18 Nov.
