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
