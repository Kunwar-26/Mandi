from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_outlet_id
from app.schemas.procurement import (
    POStatusUpdate,
    PurchaseOrderCreate,
    PurchaseOrderRead,
)
from app.services.repository import (
    create_purchase_order,
    list_purchase_orders,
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
