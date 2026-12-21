from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_list_and_create_vendor() -> None:
    resp = client.get("/api/v1/vendors")
    assert resp.status_code == 200
    vendors = resp.json()
    assert len(vendors) >= 2

    created = client.post(
        "/api/v1/vendors",
        json={
            "name": "Sharma Packaging Works",
            "whatsapp_number": "+91 98765 43210",
            "payment_terms_days": 15,
            "reliability_score": 4.7,
        },
    )
    assert created.status_code == 201
    assert created.json()["name"] == "Sharma Packaging Works"


def test_create_and_update_purchase_order() -> None:
    vendors = client.get("/api/v1/vendors").json()
    vendor_id = vendors[0]["id"]

    po_resp = client.post(
        "/api/v1/purchase-orders",
        json={
            "vendor_id": vendor_id,
            "channel": "whatsapp",
            "delivery_note": "Deliver before 9 AM",
            "items": [
                {
                    "ingredient_name": "Amul Butter",
                    "qty": 10,
                    "unit": "kg",
                    "expected_unit_price": 520.0,
                }
            ],
        },
    )
    assert po_resp.status_code == 201
    po = po_resp.json()
    assert po["status"] == "draft"
    assert po["total_estimated"] == 5200.0
    assert "Amul Butter" in po["dispatch_message"]

    patch_resp = client.patch(
        f"/api/v1/purchase-orders/{po['id']}/status",
        json={"status": "sent"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "sent"
