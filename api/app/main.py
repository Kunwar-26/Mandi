from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.db import get_audit, init_db, list_audits, save_audit
from app.schemas import (
    AuditSummary,
    InvoiceAuditResult,
    NegotiationDraftRequest,
    NegotiationDraftResponse,
)
from app.services.auditor import audit_invoice
from app.services.extractor import extract_invoice_with_gemini, get_sample_invoice
from app.services.negotiator import build_negotiation_draft


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="MANDI Procurement API",
    version="0.1.0",
    description="AI-powered invoice audit, SKU normalization, and WhatsApp negotiation copilot for Indian F&B.",
    lifespan=lifespan,
)

cors_origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.post("/api/v1/invoices/demo", response_model=InvoiceAuditResult)
def run_demo_audit(
    sample_key: Literal["bengaluru_cafe", "mumbai_bakery"] = "bengaluru_cafe",
    vendor_phone: str | None = None,
    tone: Literal["professional", "warm", "hinglish"] = "professional",
):
    extracted = get_sample_invoice(sample_key)
    result = audit_invoice(
        extracted=extracted,
        source="sample_demo",
        vendor_phone=vendor_phone,
        tone=tone,
    )
    save_audit(result)
    return result


@app.post("/api/v1/invoices/audit", response_model=InvoiceAuditResult)
async def audit_uploaded_invoice(
    file: UploadFile = File(...),
    vendor_phone: str | None = Form(default=None),
    tone: Literal["professional", "warm", "hinglish"] = Form(default="professional"),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    mime_type = file.content_type or "image/jpeg"
    try:
        extracted = extract_invoice_with_gemini(content, mime_type)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"OCR extraction failed: {exc}") from exc

    result = audit_invoice(
        extracted=extracted,
        source="gemini_ocr",
        vendor_phone=vendor_phone,
        tone=tone,
    )
    save_audit(result)
    return result


@app.get("/api/v1/invoices", response_model=list[AuditSummary])
def get_recent_audits():
    return list_audits()


@app.get("/api/v1/invoices/{audit_id}", response_model=InvoiceAuditResult)
def get_single_audit(audit_id: str):
    result = get_audit(audit_id)
    if not result:
        raise HTTPException(status_code=404, detail="Audit not found.")
    return result


@app.post("/api/v1/negotiations/draft", response_model=NegotiationDraftResponse)
def regenerate_draft(req: NegotiationDraftRequest):
    msg, wa_url = build_negotiation_draft(
        vendor_name=req.vendor_name,
        items=req.items,
        vendor_phone=req.vendor_phone,
        tone=req.tone,
    )
    return NegotiationDraftResponse(message=msg, whatsapp_url=wa_url)
