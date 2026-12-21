from fastapi.testclient import TestClient

from app.main import app
from app.services.normalizer import normalize_line_item


def test_unit_normalization_indian_packs():
    butter = normalize_line_item("Amul Btr Unsalted 500g x 20", 2, "carton (500g x 20)")
    assert butter.canonical_sku == "butter_unsalted"
    assert butter.base_unit == "kg"
    assert butter.normalized_quantity == 20.0

    oil = normalize_line_item("Fortune Refined Sunflower Oil", 3, "15L tin")
    assert oil.canonical_sku == "refined_sunflower_oil"
    assert oil.base_unit == "L"
    assert oil.normalized_quantity == 45.0

    maida = normalize_line_item("Refined Bakery Maida Bori", 4, "bori (50kg)")
    assert maida.canonical_sku == "maida_flour"
    assert maida.base_unit == "kg"
    assert maida.normalized_quantity == 200.0


def test_demo_audit_endpoint_detects_savings_and_math_error():
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/invoices/demo",
            params={"sample_key": "bengaluru_cafe", "tone": "hinglish"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_potential_savings_inr"] > 0
        assert data["flagged_count"] >= 3
        assert "Namaste" in data["negotiation_draft"]

        statuses = {item["canonical_sku"]: item["status"] for item in data["items"]}
        assert statuses["tomato_fresh"] == "math_error"
        assert statuses["arabica_coffee_beans"] == "overpriced"

        history = client.get("/api/v1/invoices")
        assert history.status_code == 200
        assert any(row["audit_id"] == data["audit_id"] for row in history.json())
