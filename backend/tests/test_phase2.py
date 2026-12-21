from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_three_way_match_detects_short_ship_and_overcharge() -> None:
    resp = client.post(
        "/api/v1/matching/three-way",
        json={
            "vendor_name": "Gupta Dairy & Wholesale Traders",
            "lines": [
                {
                    "ingredient_name": "Amul Butter",
                    "unit": "kg",
                    "po_qty": 20,
                    "po_unit_price": 520,
                    "received_qty": 18,
                    "invoiced_qty": 20,
                    "invoiced_unit_price": 575,
                },
                {
                    "ingredient_name": "Red Onion",
                    "unit": "kg",
                    "po_qty": 50,
                    "po_unit_price": 32,
                    "received_qty": 50,
                    "invoiced_qty": 50,
                    "invoiced_unit_price": 32,
                },
            ],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["match_status"] == "discrepancy"
    assert data["payable_recommended"] == 10960.0
    assert data["total_disputed_amount"] == 2140.0
    assert data["lines"][0]["status"] == "overbilled"
    assert data["lines"][1]["status"] == "matched"


def test_dynamic_recipe_costing() -> None:
    recipes = client.get("/api/v1/recipes").json()
    assert len(recipes) >= 2
    assert recipes[0]["total_ingredient_cost"] > 0

    created = client.post(
        "/api/v1/recipes",
        json={
            "dish_name": "Cold Coffee",
            "category": "beverage",
            "selling_price": 180.0,
            "target_food_cost_pct": 25.0,
            "ingredients": [
                {"ingredient_name": "Full Cream Milk", "qty_per_dish": 0.25, "unit": "L"},
                {"ingredient_name": "Roasted Coffee Beans", "qty_per_dish": 0.02, "unit": "kg"},
            ],
        },
    )
    assert created.status_code == 201
    dish = created.json()
    assert dish["dish_name"] == "Cold Coffee"
    assert dish["total_ingredient_cost"] == 33.6
    assert dish["actual_food_cost_pct"] == 18.7
    assert dish["margin_alert"] is False


def test_gpo_pool_join() -> None:
    pools = client.get("/api/v1/gpo/pools").json()
    open_pool = next(p for p in pools if p["status"] == "open")
    before_qty = open_pool["committed_qty"]

    joined = client.post(
        f"/api/v1/gpo/pools/{open_pool['id']}/join",
        json={"qty": 25},
    )
    assert joined.status_code == 200
    assert joined.json()["committed_qty"] == before_qty + 25
