from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from app.core.auth import get_current_outlet_id
from app.schemas.integrations import (
    AccountingExportRequest,
    POSRequisitionRequest,
    RequisitionSuggestion,
    WhatsAppWebhookPayload,
)
from app.schemas.procurement import WhatsAppMessageRead
from app.services.integrations import (
    SAMPLE_POS_SALES,
    compute_smart_requisition,
    generate_tally_xml,
    generate_zoho_csv,
    parse_vendor_whatsapp_reply,
    parse_whatsapp_order_message,
)
from app.services.repository import apply_vendor_whatsapp_reply, list_whatsapp_messages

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


@router.get("/integrations/whatsapp/messages", response_model=list[WhatsAppMessageRead])
async def get_whatsapp_messages(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[WhatsAppMessageRead]:
    """List outbound PO dispatches and inbound vendor replies for the active outlet."""
    return list_whatsapp_messages(outlet_id=outlet_id)


@router.post("/webhooks/whatsapp")
async def receive_whatsapp_message(
    payload: WhatsAppWebhookPayload,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> dict[str, object]:
    """Receive an incoming WhatsApp message (owner order or supplier PO reply)."""
    vendor_reply = parse_vendor_whatsapp_reply(payload.message_text)
    if vendor_reply["intent"] in ("confirmed", "counter_quote", "rejected"):
        updated_po = apply_vendor_whatsapp_reply(
            outlet_id=outlet_id,
            from_number=payload.from_number,
            message_text=payload.message_text,
            intent=str(vendor_reply["intent"]),
            quoted_unit_price=(
                float(vendor_reply["quoted_unit_price"])
                if vendor_reply["quoted_unit_price"] is not None
                else None
            ),
            delivery_eta=(
                str(vendor_reply["delivery_eta"]) if vendor_reply["delivery_eta"] else None
            ),
        )
        return {
            "from_number": payload.from_number,
            "kind": "vendor_reply",
            "updated_po_id": updated_po.id if updated_po else None,
            **vendor_reply,
        }

    parsed = parse_whatsapp_order_message(payload.message_text)
    return {
        "from_number": payload.from_number,
        "kind": "owner_order",
        **parsed,
    }
