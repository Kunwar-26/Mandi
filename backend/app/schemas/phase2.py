from typing import Literal

from pydantic import BaseModel, Field

from app.services.normalizer import BaseUnit


class MatchLineInput(BaseModel):
    ingredient_name: str = Field(..., min_length=1)
    unit: BaseUnit = "kg"
    po_qty: float = Field(..., ge=0)
    po_unit_price: float = Field(..., ge=0)
    received_qty: float = Field(..., ge=0)
    invoiced_qty: float = Field(..., ge=0)
    invoiced_unit_price: float = Field(..., ge=0)
    hsn_code: str | None = None
    gst_rate: float = Field(default=0.0, ge=0, le=28)


class ThreeWayMatchRequest(BaseModel):
    purchase_order_id: str | None = None
    vendor_name: str = Field(..., min_length=1)
    lines: list[MatchLineInput] = Field(..., min_length=1)


class MatchLineResult(BaseModel):
    ingredient_name: str
    unit: BaseUnit
    po_amount: float
    received_amount: float
    invoiced_amount: float
    qty_variance: float
    rate_variance: float
    overcharge_amount: float
    status: Literal["matched", "short_shipped", "rate_mismatch", "overbilled"]
    note: str


class ThreeWayMatchResponse(BaseModel):
    match_status: Literal["matched", "discrepancy"]
    vendor_name: str
    total_po_amount: float
    total_received_amount: float
    total_invoiced_amount: float
    payable_recommended: float
    total_disputed_amount: float
    lines: list[MatchLineResult]


class RecipeIngredientInput(BaseModel):
    ingredient_name: str = Field(..., min_length=1)
    qty_per_dish: float = Field(..., gt=0)
    unit: BaseUnit = "kg"


class RecipeCreate(BaseModel):
    dish_name: str = Field(..., min_length=1)
    category: str = "main"
    selling_price: float = Field(..., gt=0)
    target_food_cost_pct: float = Field(default=30.0, gt=0, le=100)
    ingredients: list[RecipeIngredientInput] = Field(..., min_length=1)


class RecipeIngredientCost(BaseModel):
    ingredient_name: str
    qty_per_dish: float
    unit: BaseUnit
    current_unit_price: float
    line_cost: float


class RecipeCostRead(BaseModel):
    id: str
    dish_name: str
    category: str
    selling_price: float
    target_food_cost_pct: float
    total_ingredient_cost: float
    actual_food_cost_pct: float
    gross_margin_inr: float
    margin_alert: bool
    ingredients: list[RecipeIngredientCost]


class GPOPoolRead(BaseModel):
    id: str
    city: str
    neighborhood: str
    ingredient_name: str
    unit: BaseUnit
    target_bulk_qty: float
    committed_qty: float
    participating_outlets: int
    market_unit_price: float
    pooled_unit_price: float
    discount_pct: float
    status: Literal["open", "locked", "fulfilled"]


class GPOJoinRequest(BaseModel):
    qty: float = Field(..., gt=0)
