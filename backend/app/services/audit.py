from typing import Literal

from app.schemas.invoice import (
    ExtractedInvoice,
    InvoiceAuditResponse,
    NormalizedLineItem,
)
from app.services.normalizer import normalize_line_item

# Baseline regional wholesale benchmarks (INR per canonical base unit: kg, L, pcs).
# In Phase 2+, these are dynamically computed from TimescaleDB/Postgres price_history.
DEFAULT_BENCHMARKS_INR: dict[str, float] = {
    "Amul Butter": 520.0,  # INR / kg
    "Butter": 500.0,
    "Red Onion": 32.0,  # INR / kg
    "Tomato": 36.0,
    "Potato": 26.0,
    "Refined Sunflower Oil": 142.0,  # INR / L
    "Refined Palm Oil": 115.0,
    "Mustard Oil": 158.0,
    "Refined Cooking Oil": 135.0,
    "Fresh Paneer": 305.0,  # INR / kg
    "Full Cream Milk": 64.0,  # INR / L
    "Mozzarella Cheese": 430.0,
    "Whole Wheat Atta": 38.0,
    "Refined Flour (Maida)": 36.0,
    "Basmati Rice": 92.0,
    "Sugar": 44.0,
    "Roasted Coffee Beans": 880.0,
    "Commercial LPG Cylinder": 1780.0,  # INR / pcs
}


def build_counter_offer_drafts(
    vendor_name: str,
    items: list[NormalizedLineItem],
    tone: Literal["polite", "firm", "urgent"] = "polite",
) -> tuple[str, str]:
    """Generate ready-to-send WhatsApp and email counter-offer drafts for flagged items."""
    flagged = [item for item in items if item.flag in {"overcharged", "watch"}]
    if not flagged:
        wa_ok = (
            f"Hi {vendor_name} team, thanks for the latest bill. "
            "All rates look aligned with our agreed pricing—please go ahead with the usual schedule."
        )
        email_ok = (
            f"Subject: Rate Confirmation — {vendor_name}\n\n"
            f"Hi {vendor_name} team,\n\n"
            "We reviewed your latest invoice and all item rates match our agreed benchmarks. "
            "Thank you for keeping pricing consistent.\n\nBest regards,"
        )
        return wa_ok, email_ok

    bullet_lines = []
    for item in flagged:
        target = item.benchmark_unit_price or item.normalized_unit_price
        bullet_lines.append(
            f"• {item.canonical_name}: billed ₹{item.normalized_unit_price:.2f}/{item.base_unit} "
            f"(our benchmark/last rate is ₹{target:.2f}/{item.base_unit})"
        )
    bullets_text = "\n".join(bullet_lines)

    if tone == "firm":
        opener = (
            f"Hi {vendor_name} team, we reviewed your latest invoice and noticed a few rates "
            "have crept above our agreed market benchmark:"
        )
        closer = (
            "We're consolidating our monthly orders this week—please revise these to the benchmark "
            "rates above so we can confirm the next PO right away."
        )
    elif tone == "urgent":
        opener = (
            f"Hi {vendor_name} team, quick check before we release payment on the latest bill—"
            "these items came in higher than our benchmark:"
        )
        closer = "Please confirm the revised credit note / updated rates today so we can clear this."
    else:
        opener = (
            f"Namaste {vendor_name} ji, hope you're doing well! While checking the latest bill, "
            "we noticed a couple of items came in slightly above our usual rate:"
        )
        closer = (
            "Since we order regularly with you, could you please match our benchmark rates above "
            "for this bill and upcoming deliveries? Happy to confirm the next order once updated."
        )

    wa_draft = f"{opener}\n\n{bullets_text}\n\n{closer}"
    email_draft = (
        f"Subject: Quick Rate Check on Latest Invoice — {vendor_name}\n\n"
        f"{opener}\n\n{bullets_text}\n\n{closer}\n\nThanks & regards,"
    )
    return wa_draft, email_draft


def audit_extracted_invoice(
    invoice: ExtractedInvoice,
    benchmarks: dict[str, float] | None = None,
    used_demo_fallback: bool = False,
) -> InvoiceAuditResponse:
    """Normalize SKUs/units, detect price creep against benchmarks, and draft counter-offers."""
    benchmark_map = benchmarks or DEFAULT_BENCHMARKS_INR
    normalized_items: list[NormalizedLineItem] = []
    total_savings = 0.0
    flagged_count = 0

    for line in invoice.line_items:
        norm = normalize_line_item(
            raw_description=line.raw_description,
            raw_qty=line.raw_qty,
            raw_unit=line.raw_unit,
            unit_price=line.unit_price,
            line_total=line.line_total,
        )
        benchmark_price = benchmark_map.get(norm.canonical_name)
        creep_pct: float | None = None
        overcharge = 0.0
        flag: Literal["ok", "watch", "overcharged"] = "ok"

        if benchmark_price and benchmark_price > 0:
            creep_pct = round(
                ((norm.normalized_unit_price - benchmark_price) / benchmark_price) * 100, 1
            )
            if creep_pct >= 8.0:
                flag = "overcharged"
            elif creep_pct >= 3.0:
                flag = "watch"

            if creep_pct > 0:
                overcharge = round(
                    (norm.normalized_unit_price - benchmark_price) * norm.normalized_base_qty,
                    2,
                )

        if flag in {"overcharged", "watch"}:
            flagged_count += 1
            total_savings += overcharge

        normalized_items.append(
            NormalizedLineItem(
                raw_description=line.raw_description,
                canonical_name=norm.canonical_name,
                base_unit=norm.base_unit,
                raw_qty=line.raw_qty,
                raw_unit=line.raw_unit,
                unit_price=line.unit_price,
                normalized_base_qty=norm.normalized_base_qty,
                normalized_unit_price=norm.normalized_unit_price,
                gst_rate=line.gst_rate,
                hsn_code=line.hsn_code,
                line_total=line.line_total,
                benchmark_unit_price=benchmark_price,
                price_creep_pct=creep_pct,
                estimated_overcharge=overcharge,
                flag=flag,
            )
        )

    wa_draft, email_draft = build_counter_offer_drafts(invoice.vendor_name, normalized_items)

    return InvoiceAuditResponse(
        vendor_name=invoice.vendor_name,
        vendor_phone=invoice.vendor_phone,
        vendor_gstin=invoice.vendor_gstin,
        invoice_number=invoice.invoice_number,
        invoice_date=invoice.invoice_date,
        total_amount=invoice.total_amount,
        total_estimated_savings=round(total_savings, 2),
        flagged_items_count=flagged_count,
        items=normalized_items,
        whatsapp_counter_offer=wa_draft,
        email_counter_offer=email_draft,
        used_demo_fallback=used_demo_fallback,
    )
