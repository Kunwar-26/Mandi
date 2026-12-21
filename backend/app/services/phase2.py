from __future__ import annotations

import uuid

from app.schemas.phase2 import (
    GPOPoolRead,
    MatchLineResult,
    RecipeCostRead,
    RecipeCreate,
    RecipeIngredientCost,
    RecipeIngredientInput,
    ThreeWayMatchRequest,
    ThreeWayMatchResponse,
)
from app.services.audit import DEFAULT_BENCHMARKS_INR
from app.services.repository import get_historical_benchmarks

# Seeded recipes for instant Phase 2 costing demo
_MEM_RECIPES: dict[str, RecipeCreate] = {
    "rec-butter-chicken": RecipeCreate(
        dish_name="Butter Chicken Bowl",
        category="main",
        selling_price=360.0,
        target_food_cost_pct=32.0,
        ingredients=[
            RecipeIngredientInput(ingredient_name="Amul Butter", qty_per_dish=0.06, unit="kg"),
            RecipeIngredientInput(ingredient_name="Tomato", qty_per_dish=0.18, unit="kg"),
            RecipeIngredientInput(ingredient_name="Red Onion", qty_per_dish=0.10, unit="kg"),
            RecipeIngredientInput(ingredient_name="Fresh Paneer", qty_per_dish=0.15, unit="kg"),
        ],
    ),
    "rec-paneer-roll": RecipeCreate(
        dish_name="Tandoori Paneer Kathi Roll",
        category="wraps",
        selling_price=220.0,
        target_food_cost_pct=30.0,
        ingredients=[
            RecipeIngredientInput(ingredient_name="Fresh Paneer", qty_per_dish=0.12, unit="kg"),
            RecipeIngredientInput(ingredient_name="Red Onion", qty_per_dish=0.05, unit="kg"),
            RecipeIngredientInput(
                ingredient_name="Refined Sunflower Oil", qty_per_dish=0.03, unit="L"
            ),
            RecipeIngredientInput(
                ingredient_name="Refined Flour (Maida)", qty_per_dish=0.08, unit="kg"
            ),
        ],
    ),
}

# Seeded neighborhood GPO pools
_MEM_GPO_POOLS: dict[str, GPOPoolRead] = {
    "gpo-oil-dlf": GPOPoolRead(
        id="gpo-oil-dlf",
        city="Gurugram",
        neighborhood="DLF Phase 4 / Galleria",
        ingredient_name="Refined Sunflower Oil",
        unit="L",
        target_bulk_qty=500.0,
        committed_qty=365.0,
        participating_outlets=9,
        market_unit_price=148.0,
        pooled_unit_price=131.0,
        discount_pct=11.5,
        status="open",
    ),
    "gpo-butter-dlf": GPOPoolRead(
        id="gpo-butter-dlf",
        city="Gurugram",
        neighborhood="DLF Phase 4 / Galleria",
        ingredient_name="Amul Butter",
        unit="kg",
        target_bulk_qty=200.0,
        committed_qty=160.0,
        participating_outlets=7,
        market_unit_price=545.0,
        pooled_unit_price=498.0,
        discount_pct=8.6,
        status="open",
    ),
    "gpo-onion-cyber": GPOPoolRead(
        id="gpo-onion-cyber",
        city="Gurugram",
        neighborhood="CyberHub / Udyog Vihar",
        ingredient_name="Red Onion",
        unit="kg",
        target_bulk_qty=1000.0,
        committed_qty=1000.0,
        participating_outlets=14,
        market_unit_price=36.0,
        pooled_unit_price=29.5,
        discount_pct=18.1,
        status="locked",
    ),
}


def run_three_way_match(payload: ThreeWayMatchRequest) -> ThreeWayMatchResponse:
    """Compare PO, received kitchen quantities, and invoiced amounts."""
    results: list[MatchLineResult] = []
    total_po = 0.0
    total_rec = 0.0
    total_inv = 0.0
    total_disputed = 0.0
    has_discrepancy = False

    for line in payload.lines:
        po_amt = round(line.po_qty * line.po_unit_price, 2)
        rec_amt = round(line.received_qty * line.po_unit_price, 2)
        inv_amt = round(line.invoiced_qty * line.invoiced_unit_price, 2)

        qty_var = round(line.invoiced_qty - line.received_qty, 4)
        rate_var = round(line.invoiced_unit_price - line.po_unit_price, 2)
        overcharge = round(max(0.0, inv_amt - rec_amt), 2)

        if qty_var > 0.001 and rate_var > 0.01:
            status = "overbilled"
            note = (
                f"Billed for {line.invoiced_qty:g} {line.unit} (received {line.received_qty:g}) "
                f"and rate +₹{rate_var:.2f}/{line.unit} above PO."
            )
        elif qty_var > 0.001 or line.received_qty < line.po_qty:
            status = "short_shipped"
            note = (
                f"Received {line.received_qty:g} {line.unit} vs PO {line.po_qty:g} "
                f"(invoiced {line.invoiced_qty:g})."
            )
        elif abs(rate_var) > 0.01:
            status = "rate_mismatch"
            note = (
                f"Invoice rate ₹{line.invoiced_unit_price:.2f} differs from PO rate "
                f"₹{line.po_unit_price:.2f}."
            )
        else:
            status = "matched"
            note = "PO, received qty, and invoice rate match."

        if status != "matched":
            has_discrepancy = True
        total_po += po_amt
        total_rec += rec_amt
        total_inv += inv_amt
        total_disputed += overcharge

        results.append(
            MatchLineResult(
                ingredient_name=line.ingredient_name,
                unit=line.unit,
                po_amount=po_amt,
                received_amount=rec_amt,
                invoiced_amount=inv_amt,
                qty_variance=qty_var,
                rate_variance=rate_var,
                overcharge_amount=overcharge,
                status=status,
                note=note,
            )
        )

    return ThreeWayMatchResponse(
        match_status="discrepancy" if has_discrepancy else "matched",
        vendor_name=payload.vendor_name,
        total_po_amount=round(total_po, 2),
        total_received_amount=round(total_rec, 2),
        total_invoiced_amount=round(total_inv, 2),
        payable_recommended=round(total_rec, 2),
        total_disputed_amount=round(total_disputed, 2),
        lines=results,
    )


def _compute_recipe_cost(recipe_id: str, recipe: RecipeCreate) -> RecipeCostRead:
    live_prices = {**DEFAULT_BENCHMARKS_INR, **get_historical_benchmarks()}
    ing_costs: list[RecipeIngredientCost] = []
    total_cost = 0.0

    for ing in recipe.ingredients:
        unit_price = live_prices.get(ing.ingredient_name, 100.0)
        line_cost = round(ing.qty_per_dish * unit_price, 2)
        total_cost += line_cost
        ing_costs.append(
            RecipeIngredientCost(
                ingredient_name=ing.ingredient_name,
                qty_per_dish=ing.qty_per_dish,
                unit=ing.unit,
                current_unit_price=unit_price,
                line_cost=line_cost,
            )
        )

    total_cost = round(total_cost, 2)
    actual_pct = round((total_cost / recipe.selling_price) * 100, 1)
    margin_inr = round(recipe.selling_price - total_cost, 2)
    return RecipeCostRead(
        id=recipe_id,
        dish_name=recipe.dish_name,
        category=recipe.category,
        selling_price=recipe.selling_price,
        target_food_cost_pct=recipe.target_food_cost_pct,
        total_ingredient_cost=total_cost,
        actual_food_cost_pct=actual_pct,
        gross_margin_inr=margin_inr,
        margin_alert=actual_pct > recipe.target_food_cost_pct,
        ingredients=ing_costs,
    )


def list_recipes() -> list[RecipeCostRead]:
    return [_compute_recipe_cost(rid, rec) for rid, rec in _MEM_RECIPES.items()]


def create_recipe(payload: RecipeCreate) -> RecipeCostRead:
    rid = f"rec-{uuid.uuid4().hex[:8]}"
    _MEM_RECIPES[rid] = payload
    return _compute_recipe_cost(rid, payload)


def list_gpo_pools() -> list[GPOPoolRead]:
    return list(_MEM_GPO_POOLS.values())


def join_gpo_pool(pool_id: str, qty: float) -> GPOPoolRead:
    pool = _MEM_GPO_POOLS.get(pool_id)
    if not pool:
        raise ValueError(f"GPO pool '{pool_id}' not found.")
    if pool.status != "open":
        raise ValueError(f"GPO pool '{pool_id}' is already {pool.status}.")

    new_committed = round(pool.committed_qty + qty, 2)
    new_status = "locked" if new_committed >= pool.target_bulk_qty else "open"
    updated = pool.model_copy(
        update={
            "committed_qty": new_committed,
            "participating_outlets": pool.participating_outlets + 1,
            "status": new_status,
        }
    )
    _MEM_GPO_POOLS[pool_id] = updated
    return updated
