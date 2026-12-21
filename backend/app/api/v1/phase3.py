from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.auth import get_current_outlet_id
from app.schemas.phase3 import (
    ExpiryAlertRead,
    IngredientForecast,
    StockBatchCreate,
    WasteLogCreate,
    WasteSummaryItem,
)
from app.services.phase3 import (
    add_stock_batch,
    list_expiry_alerts,
    list_price_forecasts,
    list_waste_analytics,
    log_waste,
)

router = APIRouter(prefix="/intelligence", tags=["phase3"])


@router.get("/expiry-alerts", response_model=list[ExpiryAlertRead])
async def get_expiry_alerts(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[ExpiryAlertRead]:
    """List perishable stock batches ordered by urgency."""
    return list_expiry_alerts(outlet_id=outlet_id)


@router.post("/stock-batches", response_model=ExpiryAlertRead, status_code=201)
async def create_stock_batch(
    payload: StockBatchCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> ExpiryAlertRead:
    """Register a perishable stock batch for shelf-life tracking."""
    return add_stock_batch(payload, outlet_id=outlet_id)


@router.get("/waste-analytics", response_model=list[WasteSummaryItem])
async def get_waste_analytics(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[WasteSummaryItem]:
    """Return 30-day waste-to-order correlation and reorder cut recommendations."""
    return list_waste_analytics(outlet_id=outlet_id)


@router.post("/waste-logs", response_model=list[WasteSummaryItem], status_code=201)
async def create_waste_log(
    payload: WasteLogCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[WasteSummaryItem]:
    """Log kitchen waste and return updated waste-to-order analytics."""
    return log_waste(payload, outlet_id=outlet_id)


@router.get("/price-forecast", response_model=list[IngredientForecast])
async def get_price_forecasts() -> list[IngredientForecast]:
    """Return historical + projected wholesale price series and buying actions."""
    return list_price_forecasts()
