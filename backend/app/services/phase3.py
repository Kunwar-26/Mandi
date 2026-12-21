from __future__ import annotations

import uuid
from datetime import date, timedelta

from app.core.db import get_supabase_client
from app.schemas.phase3 import (
    ExpiryAlertRead,
    IngredientForecast,
    PricePoint,
    StockBatchCreate,
    WasteLogCreate,
    WasteSummaryItem,
)
from app.services.audit import DEFAULT_BENCHMARKS_INR
from app.services.repository import DEFAULT_OUTLET_ID, is_supabase_configured

_MEM_BATCHES: list[dict] = [
    {
        "id": "bat-paneer-1",
        "ingredient_name": "Fresh Paneer",
        "qty_remaining": 3.5,
        "unit": "kg",
        "days_until_expiry": 1,
    },
    {
        "id": "bat-tomato-1",
        "ingredient_name": "Tomato",
        "qty_remaining": 12.0,
        "unit": "kg",
        "days_until_expiry": 2,
    },
    {
        "id": "bat-milk-1",
        "ingredient_name": "Full Cream Milk",
        "qty_remaining": 18.0,
        "unit": "L",
        "days_until_expiry": 3,
    },
    {
        "id": "bat-onion-1",
        "ingredient_name": "Red Onion",
        "qty_remaining": 45.0,
        "unit": "kg",
        "days_until_expiry": 9,
    },
]

_MEM_WASTE: list[dict] = [
    {
        "ingredient_name": "Tomato",
        "unit": "kg",
        "purchased_qty_30d": 180.0,
        "wasted_qty_30d": 22.5,
    },
    {
        "ingredient_name": "Fresh Paneer",
        "unit": "kg",
        "purchased_qty_30d": 65.0,
        "wasted_qty_30d": 6.5,
    },
    {
        "ingredient_name": "Red Onion",
        "unit": "kg",
        "purchased_qty_30d": 240.0,
        "wasted_qty_30d": 7.2,
    },
]


def _classify_expiry(ingredient: str, days: int) -> tuple[str, str]:
    if days <= 2:
        return (
            "critical",
            f"Use {ingredient} in today's prep or run a daily special; skip tomorrow's reorder",
        )
    if days <= 4:
        return (
            "use_soon",
            f"Prioritize FIFO rotation for {ingredient} and trim next PO by 20%",
        )
    return "fresh", "Stock window healthy; keep standard reorder cadence"


def list_expiry_alerts(outlet_id: str = DEFAULT_OUTLET_ID) -> list[ExpiryAlertRead]:
    rows = _MEM_BATCHES
    if is_supabase_configured():
        client = get_supabase_client()
        resp = (
            client.table("stock_batches")
            .select("*")
            .eq("outlet_id", outlet_id)
            .order("expiry_date")
            .execute()
        )
        if resp.data:
            today = date.today()
            rows = []
            for r in resp.data:
                exp = date.fromisoformat(r["expiry_date"])
                days_left = max(0, (exp - today).days)
                rows.append(
                    {
                        "id": r["id"],
                        "ingredient_name": r["ingredient_name"],
                        "qty_remaining": float(r["qty_remaining"]),
                        "unit": r["unit"],
                        "days_until_expiry": days_left,
                    }
                )

    alerts: list[ExpiryAlertRead] = []
    for batch in sorted(rows, key=lambda b: b["days_until_expiry"]):
        severity, rec = _classify_expiry(batch["ingredient_name"], batch["days_until_expiry"])
        alerts.append(
            ExpiryAlertRead(
                id=batch["id"],
                ingredient_name=batch["ingredient_name"],
                qty_remaining=batch["qty_remaining"],
                unit=batch["unit"],
                days_until_expiry=batch["days_until_expiry"],
                severity=severity,  # type: ignore[arg-type]
                recommendation=rec,
            )
        )
    return alerts


def add_stock_batch(
    payload: StockBatchCreate, outlet_id: str = DEFAULT_OUTLET_ID
) -> ExpiryAlertRead:
    if not is_supabase_configured():
        bid = f"bat-{uuid.uuid4().hex[:8]}"
        _MEM_BATCHES.append(
            {
                "id": bid,
                "ingredient_name": payload.ingredient_name,
                "qty_remaining": payload.qty_remaining,
                "unit": payload.unit,
                "days_until_expiry": payload.days_until_expiry,
            }
        )
    else:
        client = get_supabase_client()
        client.table("outlets").upsert(
            {"id": outlet_id, "name": "Demo Kitchen", "business_type": "restaurant"},
            on_conflict="id",
        ).execute()
        exp_date = (date.today() + timedelta(days=payload.days_until_expiry)).isoformat()
        resp = (
            client.table("stock_batches")
            .insert(
                {
                    "outlet_id": outlet_id,
                    "ingredient_name": payload.ingredient_name,
                    "qty_remaining": payload.qty_remaining,
                    "unit": payload.unit,
                    "expiry_date": exp_date,
                }
            )
            .execute()
        )
        bid = resp.data[0]["id"]

    severity, rec = _classify_expiry(payload.ingredient_name, payload.days_until_expiry)
    return ExpiryAlertRead(
        id=bid,
        ingredient_name=payload.ingredient_name,
        qty_remaining=payload.qty_remaining,
        unit=payload.unit,
        days_until_expiry=payload.days_until_expiry,
        severity=severity,  # type: ignore[arg-type]
        recommendation=rec,
    )


def list_waste_analytics(outlet_id: str = DEFAULT_OUTLET_ID) -> list[WasteSummaryItem]:
    rows = list(_MEM_WASTE)
    if is_supabase_configured():
        client = get_supabase_client()
        resp = client.table("waste_logs").select("*").eq("outlet_id", outlet_id).execute()
        if resp.data:
            agg: dict[str, dict] = {}
            for r in resp.data:
                name = r["ingredient_name"]
                if name not in agg:
                    agg[name] = {
                        "ingredient_name": name,
                        "unit": r["unit"],
                        "purchased_qty_30d": 100.0,
                        "wasted_qty_30d": 0.0,
                    }
                agg[name]["wasted_qty_30d"] = round(
                    agg[name]["wasted_qty_30d"] + float(r["wasted_qty"]), 2
                )
            rows = list(agg.values())

    items: list[WasteSummaryItem] = []
    for row in rows:
        purchased = row["purchased_qty_30d"]
        wasted = row["wasted_qty_30d"]
        pct = round((wasted / purchased) * 100, 1) if purchased > 0 else 0.0
        unit_price = DEFAULT_BENCHMARKS_INR.get(row["ingredient_name"], 50.0)
        loss_inr = round(wasted * unit_price, 2)
        cut_pct = min(30, max(0, round(pct * 0.8))) if pct >= 5.0 else 0
        items.append(
            WasteSummaryItem(
                ingredient_name=row["ingredient_name"],
                unit=row["unit"],
                purchased_qty_30d=purchased,
                wasted_qty_30d=wasted,
                waste_pct=pct,
                estimated_loss_inr=loss_inr,
                recommended_order_cut_pct=cut_pct,
            )
        )
    return sorted(items, key=lambda x: x.estimated_loss_inr, reverse=True)


def log_waste(
    payload: WasteLogCreate, outlet_id: str = DEFAULT_OUTLET_ID
) -> list[WasteSummaryItem]:
    if not is_supabase_configured():
        for row in _MEM_WASTE:
            if row["ingredient_name"].lower() == payload.ingredient_name.lower():
                row["wasted_qty_30d"] = round(row["wasted_qty_30d"] + payload.wasted_qty, 2)
                break
        else:
            _MEM_WASTE.append(
                {
                    "ingredient_name": payload.ingredient_name,
                    "unit": payload.unit,
                    "purchased_qty_30d": max(payload.wasted_qty * 5, 20.0),
                    "wasted_qty_30d": payload.wasted_qty,
                }
            )
        return list_waste_analytics(outlet_id)

    client = get_supabase_client()
    client.table("outlets").upsert(
        {"id": outlet_id, "name": "Demo Kitchen", "business_type": "restaurant"},
        on_conflict="id",
    ).execute()
    unit_price = DEFAULT_BENCHMARKS_INR.get(payload.ingredient_name, 50.0)
    client.table("waste_logs").insert(
        {
            "outlet_id": outlet_id,
            "ingredient_name": payload.ingredient_name,
            "wasted_qty": payload.wasted_qty,
            "unit": payload.unit,
            "reason": payload.reason,
            "estimated_loss_inr": round(payload.wasted_qty * unit_price, 2),
        }
    ).execute()
    return list_waste_analytics(outlet_id)


def list_price_forecasts() -> list[IngredientForecast]:
    return [
        IngredientForecast(
            ingredient_name="Red Onion",
            unit="kg",
            current_price=32.0,
            forecast_next_month=37.5,
            expected_change_pct=17.2,
            action="stock_up",
            rationale="Post-monsoon mandi arrivals tighten in Jan; lock a 2-week forward rate now",
            series=[
                PricePoint(month="Aug", price_inr=27.0),
                PricePoint(month="Sep", price_inr=29.5),
                PricePoint(month="Oct", price_inr=31.0),
                PricePoint(month="Nov", price_inr=30.5),
                PricePoint(month="Dec", price_inr=32.0),
                PricePoint(month="Jan", price_inr=37.5, is_forecast=True),
                PricePoint(month="Feb", price_inr=39.0, is_forecast=True),
            ],
        ),
        IngredientForecast(
            ingredient_name="Amul Butter",
            unit="kg",
            current_price=520.0,
            forecast_next_month=538.0,
            expected_change_pct=3.5,
            action="lock_rate",
            rationale="Dairy input costs trending mildly upward; lock quarterly rate via GPO",
            series=[
                PricePoint(month="Aug", price_inr=505.0),
                PricePoint(month="Sep", price_inr=510.0),
                PricePoint(month="Oct", price_inr=515.0),
                PricePoint(month="Nov", price_inr=518.0),
                PricePoint(month="Dec", price_inr=520.0),
                PricePoint(month="Jan", price_inr=538.0, is_forecast=True),
                PricePoint(month="Feb", price_inr=542.0, is_forecast=True),
            ],
        ),
        IngredientForecast(
            ingredient_name="Refined Sunflower Oil",
            unit="L",
            current_price=142.0,
            forecast_next_month=138.0,
            expected_change_pct=-2.8,
            action="buy_spot",
            rationale="Import duties stabilizing; buy weekly spot rather than over-committing",
            series=[
                PricePoint(month="Aug", price_inr=149.0),
                PricePoint(month="Sep", price_inr=147.0),
                PricePoint(month="Oct", price_inr=145.0),
                PricePoint(month="Nov", price_inr=144.0),
                PricePoint(month="Dec", price_inr=142.0),
                PricePoint(month="Jan", price_inr=138.0, is_forecast=True),
                PricePoint(month="Feb", price_inr=136.0, is_forecast=True),
            ],
        ),
    ]
