from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.invoice import NormalizedLineItem
from app.services.normalizer import BaseUnit


class POSSaleItem(BaseModel):
    dish_name: str = Field(..., min_length=1)
    qty_sold: int = Field(..., ge=0)


class POSRequisitionRequest(BaseModel):
    pos_provider: Literal["petpooja", "posist", "urbanpiper", "square"] = "petpooja"
    sales: list[POSSaleItem] = Field(..., min_length=1)


class RequisitionSuggestion(BaseModel):
    ingredient_name: str
    unit: BaseUnit
    consumed_qty: float
    stock_on_hand: float
    suggested_order_qty: float
    estimated_unit_price: float
    estimated_cost: float


class AccountingExportRequest(BaseModel):
    format: Literal["tally_xml", "zoho_csv"] = "tally_xml"
    vendor_name: str
    vendor_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    total_amount: float
    items: list[NormalizedLineItem]


class WhatsAppWebhookPayload(BaseModel):
    from_number: str = Field(..., min_length=3)
    message_text: str = Field(..., min_length=1)
