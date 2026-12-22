import struct

from fastapi.testclient import TestClient

from app.main import app
from app.services.telephony import (
    downsample_24k_to_8k,
    pcm16_to_ulaw,
    ulaw_to_pcm16,
)

client = TestClient(app)


def test_ulaw_pcm_roundtrip_and_downsample() -> None:
    samples = [0, 1000, -1000, 12000, -12000, 20000]
    pcm = struct.pack(f"<{len(samples)}h", *samples)
    ulaw = pcm16_to_ulaw(pcm)
    assert len(ulaw) == len(samples)
    decoded = struct.unpack(f"<{len(samples)}h", ulaw_to_pcm16(ulaw))
    for orig, dec in zip(samples, decoded, strict=True):
        assert abs(orig - dec) < 600

    pcm_24k = struct.pack("<6h", 300, 300, 300, -600, -600, -600)
    pcm_8k = downsample_24k_to_8k(pcm_24k)
    assert struct.unpack("<2h", pcm_8k) == (300, -600)


def test_twiml_webhook_returns_stream_xml() -> None:
    resp = client.post(
        "/api/v1/telephony/twiml",
        params={"vendor_name": "Gupta Dairy", "item": "Amul Butter", "target_price": 520},
    )
    assert resp.status_code == 200
    assert "application/xml" in resp.headers["content-type"]
    assert "<Stream url=" in resp.text
    assert 'name="vendor_name" value="Gupta Dairy"' in resp.text


def test_outbound_call_requires_twilio_config() -> None:
    resp = client.post(
        "/api/v1/telephony/call",
        json={
            "to_number": "+919811044219",
            "vendor_name": "Gupta Dairy",
            "item": "Amul Butter",
            "qty": 20,
            "unit": "kg",
            "target_price": 520,
            "walk_away_price": 545,
        },
    )
    assert resp.status_code == 503
    assert "TWILIO_ACCOUNT_SID" in resp.json()["detail"]
