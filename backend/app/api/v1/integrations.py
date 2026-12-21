from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse

from app.schemas.integrations import (
    AccountingExportRequest,
    POSRequisitionRequest,
    RequisitionSuggestion,
    WhatsAppWebhookPayload,
)
from app.services.integrations import (
    SAMPLE_POS_SALES,
    compute_smart_requisition,
    generate_tally_xml,
    generate_zoho_csv,
    parse_whatsapp_order_message,
)

router = APIRouter(tags=["integrations"])


@router.get(
    "/integrations/pos/sample-requisition",
    response_model=list[RequisitionSuggestion],
)
async def sample_pos_requisition() -> list[RequisitionSuggestion]:
    """Preview smart reorder suggestions from sample Petpooja daily dish sales."""
    return compute_smart_requisition(SAMPLE_POS_SALES)


@router.post(
    "/integrations/pos/requisition",
    response_model=list[RequisitionSuggestion],
)
async def pos_requisition(payload: POSRequisitionRequest) -> list[RequisitionSuggestion]:
    """Compute ingredient reorder suggestions from POS sales velocity."""
    return compute_smart_requisition(payload.sales)


@router.post("/integrations/accounting/export", response_class=PlainTextResponse)
async def export_accounting_bill(payload: AccountingExportRequest) -> PlainTextResponse:
    """Export an audited invoice as TallyPrime XML or Zoho Books CSV."""
    if payload.format == "tally_xml":
        xml = generate_tally_xml(payload)
        return PlainTextResponse(content=xml, media_type="application/xml")
    csv_text = generate_zoho_csv(payload)
    return PlainTextResponse(content=csv_text, media_type="text/csv")


@router.get("/webhooks/whatsapp", response_class=PlainTextResponse)
async def verify_whatsapp_webhook(
    hub_mode: str = Query(alias="hub.mode", default=""),
    hub_verify_token: str = Query(alias="hub.verify_token", default=""),
    hub_challenge: str = Query(alias="hub.challenge", default=""),
) -> PlainTextResponse:
    """Meta WhatsApp Business API webhook verification handshake."""
    if hub_mode == "subscribe" and hub_verify_token:
        return PlainTextResponse(content=hub_challenge)
    raise HTTPException(status_code=403, detail="Invalid WhatsApp verification token.")


@router.post("/webhooks/whatsapp")
async def receive_whatsapp_message(payload: WhatsAppWebhookPayload) -> dict[str, object]:
    """Receive an incoming WhatsApp order message and return parsed items + reply."""
    parsed = parse_whatsapp_order_message(payload.message_text)
    return {
        "from_number": payload.from_number,
        **parsed,
    }
