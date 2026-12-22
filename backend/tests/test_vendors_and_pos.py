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


def test_multi_outlet_and_po_spend_approval() -> None:
    outlets_resp = client.get("/api/v1/outlets")
    assert outlets_resp.status_code == 200
    assert len(outlets_resp.json()) >= 1

    new_outlet = client.post(
        "/api/v1/outlets",
        json={
            "name": "Mandi Cloud Kitchen South",
            "business_type": "cloud_kitchen",
            "city": "Delhi",
            "approval_threshold": 5000.0,
        },
    )
    assert new_outlet.status_code == 201
    outlet_id = new_outlet.json()["id"]

    vendors = client.get("/api/v1/vendors").json()
    high_po = client.post(
        "/api/v1/purchase-orders",
        headers={"X-Outlet-Id": outlet_id},
        json={
            "vendor_id": vendors[0]["id"],
            "channel": "whatsapp",
            "items": [
                {
                    "ingredient_name": "Amul Butter",
                    "qty": 20,
                    "unit": "kg",
                    "expected_unit_price": 520.0,
                }
            ],
        },
    )
    assert high_po.status_code == 201
    po = high_po.json()
    assert po["status"] == "pending_approval"

    approved = client.post(
        f"/api/v1/purchase-orders/{po['id']}/approve",
        headers={"X-Outlet-Id": outlet_id},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "draft"
    assert approved.json()["approved_by"] == "Owner"
