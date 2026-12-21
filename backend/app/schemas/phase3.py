from typing import Literal

from pydantic import BaseModel, Field

from app.services.normalizer import BaseUnit


class StockBatchCreate(BaseModel):
    ingredient_name: str = Field(..., min_length=1)
    qty_remaining: float = Field(..., gt=0)
    unit: BaseUnit = "kg"
    days_until_expiry: int = Field(..., ge=0, le=365)


class ExpiryAlertRead(BaseModel):
    id: str
    ingredient_name: str
    qty_remaining: float
    unit: BaseUnit
    days_until_expiry: int
    severity: Literal["critical", "use_soon", "fresh"]
    recommendation: str


class WasteLogCreate(BaseModel):
    ingredient_name: str = Field(..., min_length=1)
    wasted_qty: float = Field(..., gt=0)
    unit: BaseUnit = "kg"
    reason: Literal["spoilage", "prep_trim", "over_ordered"] = "spoilage"


class WasteSummaryItem(BaseModel):
    ingredient_name: str
    unit: BaseUnit
    purchased_qty_30d: float
    wasted_qty_30d: float
    waste_pct: float
    estimated_loss_inr: float
    recommended_order_cut_pct: int


class PricePoint(BaseModel):
    month: str
    price_inr: float
    is_forecast: bool = False


class IngredientForecast(BaseModel):
    ingredient_name: str
    unit: BaseUnit
    current_price: float
    forecast_next_month: float
    expected_change_pct: float
    action: Literal["lock_rate", "buy_spot", "stock_up"]
    rationale: str
    series: list[PricePoint]
