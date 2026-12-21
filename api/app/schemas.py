from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class RawLineItem(BaseModel):
    raw_name: str
    quantity: float = Field(gt=0)
    raw_unit: str
    unit_price_inr: float = Field(ge=0)
    gst_percent: float = Field(default=0.0, ge=0)
    line_total_inr: float = Field(ge=0)


class ExtractedInvoice(BaseModel):
    vendor_name: str
    vendor_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    city: str = "Bengaluru"
    line_items: list[RawLineItem]


class AuditedLineItem(BaseModel):
    raw_name: str
    canonical_sku: str | None = None
    canonical_name: str
    base_unit: str
    normalized_quantity: float
    billed_rate_per_base_unit: float
    benchmark_rate_per_base_unit: float | None = None
    line_total_inr: float
    expected_line_total_inr: float
    math_discrepancy_inr: float
    potential_savings_inr: float
    variance_percent: float | None = None
    status: Literal["overpriced", "fair", "great_deal", "math_error", "unmapped"]


class InvoiceAuditResult(BaseModel):
    audit_id: str
    vendor_name: str
    vendor_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    city: str
    source: Literal["gemini_ocr", "sample_demo"]
    total_billed_inr: float
    total_potential_savings_inr: float
    total_math_discrepancy_inr: float
    flagged_count: int
    items: list[AuditedLineItem]
    negotiation_draft: str
    whatsapp_url: str | None = None


class NegotiationDraftRequest(BaseModel):
    vendor_name: str
    vendor_phone: str | None = None
    tone: Literal["professional", "warm", "hinglish"] = "professional"
    items: list[AuditedLineItem]


class NegotiationDraftResponse(BaseModel):
    message: str
    whatsapp_url: str | None = None


class AuditSummary(BaseModel):
    audit_id: str
    created_at: str
    vendor_name: str
    city: str
    total_billed_inr: float
    total_potential_savings_inr: float
    flagged_count: int
