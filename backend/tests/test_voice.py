from fastapi.testclient import TestClient

from app.api.v1.voice import build_negotiation_prompt
from app.main import app

client = TestClient(app)


def test_negotiation_prompt_includes_guardrails() -> None:
    prompt = build_negotiation_prompt(
        vendor_name="Gupta Dairy",
        item="Amul Butter",
        qty=20,
        unit="kg",
        target_price=520,
        walk_away_price=545,
        language="Hinglish",
    )
    assert "AI purchasing" in prompt
    assert "520" in prompt
    assert "545" in prompt
    assert "Never commit money" in prompt


def test_extract_quote_from_transcript() -> None:
    resp = client.post(
        "/api/v1/voice/extract-quote",
        json={
            "vendor_name": "Gupta Dairy",
            "item": "Amul Butter",
            "unit": "kg",
            "transcript": "Supplier: Best I can do is ₹525 per kg, delivery by 8 AM tomorrow.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["quoted_unit_price"] == 525.0
    assert "525.00" in data["summary"]


def test_save_and_list_voice_calls() -> None:
    create_resp = client.post(
        "/api/v1/voice/calls",
        json={
            "vendor_name": "Gupta Dairy",
            "channel": "simulator",
            "item": "Amul Butter",
            "qty": 20,
            "unit": "kg",
            "target_price": 520,
            "walk_away_price": 545,
            "language": "Hinglish",
            "transcript": [
                {"speaker": "mandi", "text": "Namaste, rate kya hai?"},
                {"speaker": "supplier", "text": "₹518 per kg, delivery tomorrow morning."},
            ],
        },
    )
    assert create_resp.status_code == 200
    saved = create_resp.json()
    assert saved["quoted_unit_price"] == 518.0
    assert saved["vendor_name"] == "Gupta Dairy"
    assert len(saved["transcript"]) == 2

    list_resp = client.get("/api/v1/voice/calls")
    assert list_resp.status_code == 200
    calls = list_resp.json()
    assert any(c["id"] == saved["id"] for c in calls)
