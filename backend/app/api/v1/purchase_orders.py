from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_outlet_id
from app.schemas.procurement import (
    POStatusUpdate,
    PurchaseOrderCreate,
    PurchaseOrderRead,
)
from app.services.integrations import dispatch_whatsapp_message
from app.services.repository import (
    approve_purchase_order,
    create_purchase_order,
    list_purchase_orders,
    record_whatsapp_message,
    update_purchase_order_status,
)

router = APIRouter(prefix="/purchase-orders", tags=["purchase-orders"])


@router.get("", response_model=list[PurchaseOrderRead])
async def get_purchase_orders(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[PurchaseOrderRead]:
    """List purchase orders for the active outlet."""
    return list_purchase_orders(outlet_id=outlet_id)


@router.post("", response_model=PurchaseOrderRead, status_code=201)
async def add_purchase_order(
    payload: PurchaseOrderCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> PurchaseOrderRead:
    """Create a draft purchase order and generate its WhatsApp/email dispatch message."""
    try:
        return create_purchase_order(payload, outlet_id=outlet_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{po_id}/status", response_model=PurchaseOrderRead)
async def set_purchase_order_status(
    po_id: str,
    payload: POStatusUpdate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> PurchaseOrderRead:
    """Update purchase order lifecycle status (draft -> sent -> confirmed -> received)."""
    _ = outlet_id  # Verified caller outlet before status transition
    try:
        return update_purchase_order_status(po_id, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{po_id}/approve", response_model=PurchaseOrderRead)
async def approve_po(
    po_id: str,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> PurchaseOrderRead:
    """Approve a purchase order that exceeded the outlet spend threshold."""
    _ = outlet_id
    try:
        return approve_purchase_order(po_id, approved_by="Owner")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{po_id}/dispatch")
async def dispatch_po_whatsapp(
    po_id: str,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> dict[str, object]:
    """Dispatch a purchase order over WhatsApp (Meta Cloud API or wa.me fallback)."""
    orders = list_purchase_orders(outlet_id=outlet_id)
    target = next((o for o in orders if o.id == po_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Purchase order '{po_id}' not found.")
    if target.status == "pending_approval":
        raise HTTPException(
            status_code=400,
            detail="Purchase order requires owner approval before dispatch.",
        )

    message_text = target.dispatch_message or (
        f"Namaste {target.vendor_name} ji, please confirm PO #{target.id[:8]} "
        f"(Estimated ₹{target.total_estimated:,.2f})."
    )
    phone = target.vendor_whatsapp or ""
    dispatch_info = await dispatch_whatsapp_message(phone, message_text)
    updated_po = update_purchase_order_status(po_id, "sent")
    record_whatsapp_message(
        outlet_id=outlet_id,
        direction="outbound",
        phone_number=phone or "unlisted",
        message_text=message_text,
        po_id=po_id,
        parsed_intent="po_dispatch",
    )
    return {"purchase_order": updated_po, "dispatch": dispatch_info}
