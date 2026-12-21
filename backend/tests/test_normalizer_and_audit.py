from fastapi.testclient import TestClient

from app.main import app
from app.services.normalizer import normalize_line_item

client = TestClient(app)


def test_normalize_multipack_peti() -> None:
    result = normalize_line_item(
        raw_description="Amul Btr 500g x 20",
        raw_qty=2,
        raw_unit="peti",
        unit_price=5750.0,
        line_total=11500.0,
    )
    assert result.canonical_name == "Amul Butter"
    assert result.base_unit == "kg"
    assert result.normalized_base_qty == 20.0
    assert result.normalized_unit_price == 575.0


def test_normalize_bulk_tin_and_bori() -> None:
    oil = normalize_line_item(
        raw_description="Fortune Refined Sunflower Oil 15L Tin",
        raw_qty=3,
        raw_unit="tin",
        unit_price=2450.0,
        line_total=7350.0,
    )
    assert oil.canonical_name == "Refined Sunflower Oil"
    assert oil.base_unit == "L"
    assert oil.normalized_base_qty == 45.0
    assert oil.normalized_unit_price == 163.33

    onion = normalize_line_item(
        raw_description="Nashik Red Onion Bori 50kg",
        raw_qty=2,
        raw_unit="bori",
        unit_price=1950.0,
        line_total=3900.0,
    )
    assert onion.canonical_name == "Red Onion"
    assert onion.base_unit == "kg"
    assert onion.normalized_base_qty == 100.0
    assert onion.normalized_unit_price == 39.0


def test_demo_invoice_audit_endpoint() -> None:
    response = client.post("/api/v1/invoices/audit/demo")
    assert response.status_code == 200
    data = response.json()
    assert data["vendor_name"] == "Gupta Dairy & Wholesale Traders"
    assert data["used_demo_fallback"] is True
    assert data["flagged_items_count"] == 3
    assert data["total_estimated_savings"] > 2000
    assert "Amul Butter" in data["whatsapp_counter_offer"]

    history = client.get("/api/v1/invoices")
    assert history.status_code == 200
    assert any(inv["vendor_name"] == "Gupta Dairy & Wholesale Traders" for inv in history.json())


def test_regenerate_counter_offer_tone() -> None:
    demo = client.post("/api/v1/invoices/audit/demo").json()
    resp = client.post(
        "/api/v1/invoices/counter-offer",
        json={
            "vendor_name": demo["vendor_name"],
            "items": demo["items"],
            "tone": "firm",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "consolidating our monthly orders" in body["whatsapp_counter_offer"]
