from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class ExtractedLineItem(BaseModel):
    """Single line item extracted from a vendor invoice."""

    raw_description: str = Field(..., description="Exact item description from the invoice")
    raw_qty: float = Field(..., gt=0, description="Quantity billed")
    raw_unit: str = Field(default="pcs", description="Unit as printed (kg, peti, bori, tin, L, pcs)")
    unit_price: float = Field(..., ge=0, description="Price per billed unit in INR")
    gst_rate: float = Field(default=0.0, ge=0, le=28, description="GST percentage if shown")
    hsn_code: str | None = Field(default=None, description="HSN/SAC code if printed")
    line_total: float = Field(..., ge=0, description="Total amount for this line in INR")


class ExtractedInvoice(BaseModel):
    """Structured invoice payload extracted via Vision + LLM."""

    vendor_name: str = Field(..., description="Supplier or distributor business name")
    vendor_phone: str | None = Field(default=None, description="Supplier phone/WhatsApp if shown")
    vendor_gstin: str | None = Field(default=None, description="15-char GSTIN if printed")
    invoice_number: str | None = Field(default=None, description="Invoice/bill number")
    invoice_date: str | None = Field(default=None, description="Invoice date in YYYY-MM-DD format")
    total_amount: float = Field(..., ge=0, description="Grand total in INR")
    line_items: list[ExtractedLineItem] = Field(default_factory=list)


class NormalizedLineItem(BaseModel):
    """Line item enriched with canonical SKU, base unit, and price-creep audit."""

    raw_description: str
    canonical_name: str
    base_unit: Literal["kg", "L", "pcs"]
    raw_qty: float
    raw_unit: str
    unit_price: float
    normalized_base_qty: float
    normalized_unit_price: float
    gst_rate: float
    hsn_code: str | None = None
    line_total: float
    benchmark_unit_price: float | None = None
    price_creep_pct: float | None = None
    estimated_overcharge: float = 0.0
    flag: Literal["ok", "watch", "overcharged"] = "ok"


class InvoiceAuditResponse(BaseModel):
    """Complete Instant Invoice Audit response with counter-offer draft."""

    vendor_name: str
    vendor_phone: str | None = None
    vendor_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    total_amount: float
    total_estimated_savings: float
    flagged_items_count: int
    items: list[NormalizedLineItem]
    whatsapp_counter_offer: str
    email_counter_offer: str
    used_demo_fallback: bool = False


class CounterOfferRequest(BaseModel):
    """Request to regenerate a counter-offer draft with custom tone or target."""

    vendor_name: str
    items: list[NormalizedLineItem]
    tone: Literal["polite", "firm", "urgent"] = "polite"
    currency: Decimal = Decimal("1.0")


class InvoiceSummaryRead(BaseModel):
    """Compact summary of a previously audited invoice."""

    id: str
    vendor_name: str
    invoice_number: str | None = None
    invoice_date: str | None = None
    total_amount: float
    status: str
    created_at: str | None = None
