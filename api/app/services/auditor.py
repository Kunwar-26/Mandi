from __future__ import annotations

import uuid
from typing import Literal

from app.schemas import AuditedLineItem, ExtractedInvoice, InvoiceAuditResult
from app.services.negotiator import build_negotiation_draft
from app.services.normalizer import normalize_line_item


def audit_invoice(
    extracted: ExtractedInvoice,
    source: Literal["gemini_ocr", "sample_demo"] = "gemini_ocr",
    vendor_phone: str | None = None,
    tone: Literal["professional", "warm", "hinglish"] = "professional",
) -> InvoiceAuditResult:
    audited_items: list[AuditedLineItem] = []
    total_billed = 0.0
    total_savings = 0.0
    total_discrepancy = 0.0
    flagged_count = 0

    for item in extracted.line_items:
        norm = normalize_line_item(item.raw_name, item.quantity, item.raw_unit)

        subtotal = item.quantity * item.unit_price_inr
        expected_total = round(subtotal * (1.0 + item.gst_percent / 100.0), 2)
        discrepancy = round(item.line_total_inr - expected_total, 2)

        billed_rate = round(item.line_total_inr / max(norm.normalized_quantity, 1e-6), 2)
        # Compare pre-tax effective rate per base unit against wholesale benchmark
        effective_pre_tax_total = item.line_total_inr / (1.0 + item.gst_percent / 100.0)
        effective_rate = round(
            effective_pre_tax_total / max(norm.normalized_quantity, 1e-6), 2
        )

        potential_savings = 0.0
        variance_pct: float | None = None
        status: Literal["overpriced", "fair", "great_deal", "math_error", "unmapped"] = "unmapped"

        if abs(discrepancy) >= 5.0:
            status = "math_error"
            flagged_count += 1
            if discrepancy > 0:
                potential_savings = discrepancy
        elif norm.benchmark_inr is not None:
            variance_pct = round(
                ((effective_rate - norm.benchmark_inr) / norm.benchmark_inr) * 100.0, 1
            )
            if variance_pct > 5.0:
                status = "overpriced"
                flagged_count += 1
                potential_savings = round(
                    max(0.0, (effective_rate - norm.benchmark_inr) * norm.normalized_quantity),
                    2,
                )
            elif variance_pct < -3.0:
                status = "great_deal"
            else:
                status = "fair"

        total_billed += item.line_total_inr
        total_savings += potential_savings
        total_discrepancy += max(0.0, discrepancy)

        audited_items.append(
            AuditedLineItem(
                raw_name=item.raw_name,
                canonical_sku=norm.canonical_sku,
                canonical_name=norm.canonical_name,
                base_unit=norm.base_unit,
                normalized_quantity=norm.normalized_quantity,
                billed_rate_per_base_unit=effective_rate if item.gst_percent > 0 else billed_rate,
                benchmark_rate_per_base_unit=norm.benchmark_inr,
                line_total_inr=round(item.line_total_inr, 2),
                expected_line_total_inr=expected_total,
                math_discrepancy_inr=discrepancy,
                potential_savings_inr=potential_savings,
                variance_percent=variance_pct,
                status=status,
            )
        )

    draft, wa_url = build_negotiation_draft(
        vendor_name=extracted.vendor_name,
        items=audited_items,
        vendor_phone=vendor_phone,
        tone=tone,
    )

    return InvoiceAuditResult(
        audit_id=str(uuid.uuid4())[:8],
        vendor_name=extracted.vendor_name,
        vendor_gstin=extracted.vendor_gstin,
        invoice_number=extracted.invoice_number,
        invoice_date=extracted.invoice_date,
        city=extracted.city,
        source=source,
        total_billed_inr=round(total_billed, 2),
        total_potential_savings_inr=round(total_savings, 2),
        total_math_discrepancy_inr=round(total_discrepancy, 2),
        flagged_count=flagged_count,
        items=audited_items,
        negotiation_draft=draft,
        whatsapp_url=wa_url,
    )
