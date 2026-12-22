from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

POStatus = Literal[
    "draft",
    "pending_approval",
    "sent",
    "confirmed",
    "received",
    "cancelled",
]
POChannel = Literal["whatsapp", "email"]


class VendorCreate(BaseModel):
    name: str = Field(..., min_length=1)
    phone: str | None = None
    whatsapp_number: str | None = None
    email: str | None = None
    gstin: str | None = None
    fssai_number: str | None = None
    payment_terms_days: int = Field(default=0, ge=0)
    reliability_score: float = Field(default=5.0, ge=1.0, le=5.0)


class VendorRead(VendorCreate):
    id: str
    outlet_id: str
    total_orders: int = 0
    avg_price_variance_pct: float = 0.0


class POLineItem(BaseModel):
    ingredient_name: str = Field(..., min_length=1)
    qty: float = Field(..., gt=0)
    unit: str = Field(default="kg")
    expected_unit_price: float = Field(..., ge=0)


class PurchaseOrderCreate(BaseModel):
    vendor_id: str
    channel: POChannel = "whatsapp"
    items: list[POLineItem] = Field(..., min_length=1)
    delivery_note: str | None = None


class PurchaseOrderRead(BaseModel):
    id: str
    outlet_id: str
    vendor_id: str
    vendor_name: str
    vendor_whatsapp: str | None = None
    status: POStatus
    channel: POChannel
    total_estimated: float
    items: list[POLineItem]
    dispatch_message: str
    delivery_note: str | None = None
    approved_by: str | None = None
    vendor_reply: str | None = None
    vendor_quoted_price: float | None = None


class POStatusUpdate(BaseModel):
    status: POStatus


class OutletCreate(BaseModel):
    name: str = Field(..., min_length=1)
    business_type: str = "restaurant"
    city: str | None = None
    approval_threshold: float = Field(default=10000.0, ge=0)


class OutletRead(OutletCreate):
    id: str


class WhatsAppMessageRead(BaseModel):
    id: str
    outlet_id: str
    po_id: str | None = None
    direction: Literal["outbound", "inbound"]
    phone_number: str
    message_text: str
    parsed_intent: str | None = None
    quoted_unit_price: float | None = None
    delivery_eta: str | None = None
    created_at: datetime | None = None
