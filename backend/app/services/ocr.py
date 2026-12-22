import base64

from google import genai

from app.core.config import settings
from app.schemas.invoice import ExtractedInvoice, ExtractedLineItem

OCR_MODELS = ("gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")

EXTRACTION_PROMPT = """
You are an expert Indian food-service invoice parser.
Extract the vendor details, invoice metadata, and every line item from this supplier bill.
Rules:
- Read rotated, crinkled, or handwritten bills carefully (including Hindi/Marathi/English).
- Preserve exact line-item descriptions in `raw_description`.
- Extract `raw_qty` and `raw_unit` (e.g. kg, g, L, ml, peti, bori, tin, pcs, dozen).
- Extract `unit_price` (INR per billed unit) and `line_total` (INR).
- Extract `gst_rate` (0, 5, 12, 18, or 28) and `hsn_code` if visible.
- Format `invoice_date` as YYYY-MM-DD if present.
""".strip()


def demo_extracted_invoice() -> ExtractedInvoice:
    """Return a realistic Indian food-service supplier invoice for instant demo/testing."""
    return ExtractedInvoice(
        vendor_name="Gupta Dairy & Wholesale Traders",
        vendor_phone="+91 98110 44219",
        vendor_gstin="07AABCG1234F1Z5",
        invoice_number="GDT/2026-27/1842",
        invoice_date="2026-12-21",
        total_amount=23990.0,
        line_items=[
            ExtractedLineItem(
                raw_description="Amul Btr 500g x 20",
                raw_qty=2,
                raw_unit="peti",
                unit_price=5750.0,
                gst_rate=12.0,
                hsn_code="0405",
                line_total=11500.0,
            ),
            ExtractedLineItem(
                raw_description="Fortune Refined Sunflower Oil 15L Tin",
                raw_qty=3,
                raw_unit="tin",
                unit_price=2450.0,
                gst_rate=5.0,
                hsn_code="1512",
                line_total=7350.0,
            ),
            ExtractedLineItem(
                raw_description="Nashik Red Onion Bori 50kg",
                raw_qty=2,
                raw_unit="bori",
                unit_price=1950.0,
                gst_rate=0.0,
                hsn_code="0703",
                line_total=3900.0,
            ),
            ExtractedLineItem(
                raw_description="Fresh Malai Paneer Block",
                raw_qty=4,
                raw_unit="kg",
                unit_price=310.0,
                gst_rate=5.0,
                hsn_code="0406",
                line_total=1240.0,
            ),
        ],
    )


def extract_invoice_with_gemini(file_bytes: bytes, mime_type: str) -> ExtractedInvoice:
    """Extract structured invoice fields using Gemini with automatic model fallback."""
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured.")

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options={"timeout": 20000, "retry_options": {"attempts": 1}},
    )
    encoded = base64.b64encode(file_bytes).decode("utf-8")
    media_type = "document" if mime_type == "application/pdf" else "image"

    last_error: Exception | None = None
    for model_name in OCR_MODELS:
        try:
            interaction = client.interactions.create(
                model=model_name,
                input=[
                    {"type": "text", "text": EXTRACTION_PROMPT},
                    {"type": media_type, "data": encoded, "mime_type": mime_type},
                ],
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": ExtractedInvoice.model_json_schema(),
                },
                store=False,
            )
            if interaction.output_text:
                return ExtractedInvoice.model_validate_json(interaction.output_text)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            continue

    raise RuntimeError(f"All Gemini OCR models failed: {last_error}")
