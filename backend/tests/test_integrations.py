from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_pos_smart_requisition() -> None:
    resp = client.get("/api/v1/integrations/pos/sample-requisition")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 4
    assert any(i["ingredient_name"] == "Fresh Paneer" and i["suggested_order_qty"] > 0 for i in items)


def test_accounting_tally_and_zoho_export() -> None:
    demo = client.post("/api/v1/invoices/audit/demo").json()
    xml_resp = client.post(
        "/api/v1/integrations/accounting/export",
        json={
            "format": "tally_xml",
            "vendor_name": demo["vendor_name"],
            "invoice_number": demo["invoice_number"],
            "invoice_date": demo["invoice_date"],
            "total_amount": demo["total_amount"],
            "items": demo["items"],
        },
    )
    assert xml_resp.status_code == 200
    assert "<ENVELOPE>" in xml_resp.text
    assert "Gupta Dairy" in xml_resp.text

    csv_resp = client.post(
        "/api/v1/integrations/accounting/export",
        json={
            "format": "zoho_csv",
            "vendor_name": demo["vendor_name"],
            "total_amount": demo["total_amount"],
            "items": demo["items"],
        },
    )
    assert csv_resp.status_code == 200
    assert "Vendor Name,Bill Number" in csv_resp.text


def test_whatsapp_webhook_order_parsing() -> None:
    verify = client.get(
        "/api/v1/webhooks/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "mandi-dev", "hub.challenge": "9988"},
    )
    assert verify.status_code == 200
    assert verify.text == "9988"

    msg = client.post(
        "/api/v1/webhooks/whatsapp",
        json={"from_number": "+919811000001", "message_text": "20 kg onion, 10 kg amul butter"},
    )
    assert msg.status_code == 200
    body = msg.json()
    assert len(body["parsed_items"]) == 2
    assert body["parsed_items"][0]["ingredient_name"] == "Red Onion"


def test_whatsapp_po_dispatch_and_vendor_reply() -> None:
    vendors = client.get("/api/v1/vendors").json()
    po = client.post(
        "/api/v1/purchase-orders",
        json={
            "vendor_id": vendors[0]["id"],
            "channel": "whatsapp",
            "items": [
                {
                    "ingredient_name": "Amul Butter",
                    "qty": 5,
                    "unit": "kg",
                    "expected_unit_price": 520.0,
                }
            ],
        },
    ).json()

    dispatch = client.post(f"/api/v1/purchase-orders/{po['id']}/dispatch")
    assert dispatch.status_code == 200
    assert dispatch.json()["purchase_order"]["status"] == "sent"
    assert dispatch.json()["dispatch"]["mode"] == "wa_me_fallback"

    reply = client.post(
        "/api/v1/webhooks/whatsapp",
        json={
            "from_number": vendors[0]["whatsapp_number"],
            "message_text": "Yes ok, confirmed! Kal subah 8 AM bhej denge.",
        },
    )
    assert reply.status_code == 200
    assert reply.json()["kind"] == "vendor_reply"
    assert reply.json()["intent"] == "confirmed"
    assert reply.json()["updated_po_id"] == po["id"]

    msgs = client.get("/api/v1/integrations/whatsapp/messages")
    assert msgs.status_code == 200
    assert len(msgs.json()) >= 2
