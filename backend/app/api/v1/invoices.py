from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.core.auth import get_current_outlet_id
from app.core.config import settings
from app.schemas.invoice import (
    CounterOfferRequest,
    InvoiceAuditResponse,
    InvoiceSummaryRead,
)
from app.services.audit import (
    DEFAULT_BENCHMARKS_INR,
    audit_extracted_invoice,
    build_counter_offer_drafts,
)
from app.services.ocr import demo_extracted_invoice, extract_invoice_with_gemini
from app.services.repository import (
    get_historical_benchmarks,
    list_invoices,
    persist_audit_result,
)

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceSummaryRead])
async def get_invoice_history(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[InvoiceSummaryRead]:
    """List recently audited invoices for the active outlet."""
    return list_invoices(outlet_id=outlet_id)

ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


@router.post("/audit/demo", response_model=InvoiceAuditResponse)
async def audit_demo_invoice(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> InvoiceAuditResponse:
    """Run an Instant Invoice Audit on a sample Indian supplier bill."""
    extracted = demo_extracted_invoice()
    benchmarks = {**DEFAULT_BENCHMARKS_INR, **get_historical_benchmarks(outlet_id)}
    result = audit_extracted_invoice(extracted, benchmarks=benchmarks, used_demo_fallback=True)
    persist_audit_result(result, outlet_id=outlet_id)
    return result


@router.post("/audit", response_model=InvoiceAuditResponse)
async def audit_uploaded_invoice(
    file: Annotated[UploadFile, File(...)],
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> InvoiceAuditResponse:
    """Upload a vendor invoice (photo or PDF) and return normalized SKUs, audit, and drafts."""
    mime_type = file.content_type or ""
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{mime_type}'. Upload JPG, PNG, WebP, or PDF.",
        )

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(file_bytes) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 10 MB limit.")

    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "GEMINI_API_KEY is not configured in backend/.env. "
                "Add your key to parse live invoices, or use POST /api/v1/invoices/audit/demo."
            ),
        )

    try:
        extracted = await run_in_threadpool(
            extract_invoice_with_gemini, file_bytes=file_bytes, mime_type=mime_type
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Invoice extraction failed: {exc}") from exc

    benchmarks = {**DEFAULT_BENCHMARKS_INR, **get_historical_benchmarks(outlet_id)}
    result = audit_extracted_invoice(
        extracted, benchmarks=benchmarks, used_demo_fallback=False
    )
    persist_audit_result(result, outlet_id=outlet_id)
    return result


@router.post("/counter-offer")
async def regenerate_counter_offer(payload: CounterOfferRequest) -> dict[str, str]:
    """Regenerate WhatsApp and email counter-offer drafts in the requested tone."""
    wa_draft, email_draft = build_counter_offer_drafts(
        vendor_name=payload.vendor_name,
        items=payload.items,
        tone=payload.tone,
    )
    return {
        "whatsapp_counter_offer": wa_draft,
        "email_counter_offer": email_draft,
    }
