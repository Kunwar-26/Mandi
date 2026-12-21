from __future__ import annotations

import json
import os
from typing import Literal

from app.schemas import ExtractedInvoice, RawLineItem


SAMPLE_INVOICES: dict[str, ExtractedInvoice] = {
    "bengaluru_cafe": ExtractedInvoice(
        vendor_name="Sri Lakshmi Dairy & Provisions",
        vendor_gstin="29AABCS1429B1ZS",
        invoice_number="SLD/2026/1148",
        invoice_date="2026-12-20",
        city="Bengaluru",
        line_items=[
            RawLineItem(
                raw_name="Amul Btr Unsalted 500g x 20",
                quantity=2,
                raw_unit="carton (500g x 20)",
                unit_price_inr=5900.0,
                gst_percent=12.0,
                line_total_inr=13216.0,
            ),
            RawLineItem(
                raw_name="Nandini Full Cream Milk",
                quantity=60,
                raw_unit="L",
                unit_price_inr=57.0,
                gst_percent=0.0,
                line_total_inr=3420.0,
            ),
            RawLineItem(
                raw_name="Chikmagalur Arabica Coffee Beans",
                quantity=10,
                raw_unit="kg",
                unit_price_inr=990.0,
                gst_percent=5.0,
                line_total_inr=10395.0,
            ),
            RawLineItem(
                raw_name="250ml Ripple Paper Coffee Cup",
                quantity=1000,
                raw_unit="pcs",
                unit_price_inr=3.95,
                gst_percent=18.0,
                line_total_inr=4661.0,
            ),
            RawLineItem(
                raw_name="Hybrid Tomato Crate",
                quantity=2,
                raw_unit="peti (20kg)",
                unit_price_inr=860.0,
                gst_percent=0.0,
                line_total_inr=1890.0,  # Intentional math discrepancy (2 * 860 = 1720)
            ),
        ],
    ),
    "mumbai_bakery": ExtractedInvoice(
        vendor_name="Mahalaxmi Wholesale Traders",
        vendor_gstin="27AAACM9812K1Z4",
        invoice_number="MWT-8834",
        invoice_date="2026-12-21",
        city="Mumbai",
        line_items=[
            RawLineItem(
                raw_name="Refined Bakery Maida Bori",
                quantity=4,
                raw_unit="bori (50kg)",
                unit_price_inr=2150.0,
                gst_percent=5.0,
                line_total_inr=9030.0,
            ),
            RawLineItem(
                raw_name="Fortune Refined Sunflower Oil",
                quantity=3,
                raw_unit="15L tin",
                unit_price_inr=2280.0,
                gst_percent=5.0,
                line_total_inr=7182.0,
            ),
            RawLineItem(
                raw_name="M-30 White Sugar",
                quantity=50,
                raw_unit="kg",
                unit_price_inr=43.0,
                gst_percent=5.0,
                line_total_inr=2257.5,
            ),
            RawLineItem(
                raw_name="Diced Mozzarella Pizza Cheese",
                quantity=12,
                raw_unit="kg",
                unit_price_inr=535.0,
                gst_percent=12.0,
                line_total_inr=7190.4,
            ),
        ],
    ),
}


def get_sample_invoice(sample_key: Literal["bengaluru_cafe", "mumbai_bakery"]) -> ExtractedInvoice:
    return SAMPLE_INVOICES[sample_key]


def extract_invoice_with_gemini(file_bytes: bytes, mime_type: str) -> ExtractedInvoice:
    """Use Gemini multimodal structured output to parse an uploaded Indian vendor invoice."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Set GEMINI_API_KEY to parse live images/PDFs, "
            "or use the Sample Demo Audit buttons."
        )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    prompt = (
        "You are an expert Indian F&B procurement accountant. "
        "Extract the vendor details and every line item from this invoice image/PDF. "
        "Return strict JSON matching the schema. Keep raw_unit exactly as printed on the bill "
        "(e.g. 'kg', '15L tin', '500g x 20', 'peti', 'bori', 'pcs')."
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=file_bytes, mime_type=mime_type),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedInvoice,
            temperature=0.1,
        ),
    )

    payload = json.loads(response.text)
    return ExtractedInvoice.model_validate(payload)
