from __future__ import annotations

import struct
from urllib.parse import urlencode
from xml.sax.saxutils import escape

import httpx

from app.core.config import settings

# Precompute 256-entry G.711 mu-law -> 16-bit linear PCM lookup table
_ULAW_TO_PCM16: list[int] = []
for _b in range(256):
    _u = ~_b & 0xFF
    _sign = _u & 0x80
    _exp = (_u >> 4) & 0x07
    _mant = _u & 0x0F
    _sample = ((_mant << 3) + 0x84) << _exp
    _sample -= 0x84
    _ULAW_TO_PCM16.append(-_sample if _sign else _sample)


def ulaw_to_pcm16(ulaw_bytes: bytes) -> bytes:
    """Decode 8kHz 8-bit G.711 mu-law audio into 16-bit little-endian linear PCM."""
    samples = [_ULAW_TO_PCM16[b] for b in ulaw_bytes]
    return struct.pack(f"<{len(samples)}h", *samples)


def _linear_to_ulaw_sample(sample: int) -> int:
    sign = 0x80 if sample < 0 else 0
    if sample < 0:
        sample = -sample
    sample = min(sample, 32635) + 0x84
    exp = 7
    mask = 0x4000
    while exp > 0 and not (sample & mask):
        exp -= 1
        mask >>= 1
    mant = (sample >> (exp + 3)) & 0x0F
    return (~(sign | (exp << 4) | mant)) & 0xFF


def pcm16_to_ulaw(pcm_bytes: bytes) -> bytes:
    """Encode 16-bit little-endian linear PCM into 8-bit G.711 mu-law."""
    count = len(pcm_bytes) // 2
    if count == 0:
        return b""
    samples = struct.unpack(f"<{count}h", pcm_bytes[: count * 2])
    return bytes(_linear_to_ulaw_sample(s) for s in samples)


def downsample_24k_to_8k(pcm_24k: bytes) -> bytes:
    """Downsample 24kHz 16-bit mono PCM to 8kHz by averaging 3-sample windows."""
    count = len(pcm_24k) // 2
    usable = count - (count % 3)
    if usable <= 0:
        return b""
    samples = struct.unpack(f"<{usable}h", pcm_24k[: usable * 2])
    out = [
        (samples[i] + samples[i + 1] + samples[i + 2]) // 3
        for i in range(0, usable, 3)
    ]
    return struct.pack(f"<{len(out)}h", *out)


def build_twiml_stream_response(
    stream_url: str,
    vendor_name: str,
    item: str,
    qty: float,
    unit: str,
    target_price: float,
    walk_away_price: float,
    language: str,
) -> str:
    """Return TwiML XML that connects an answered call to our Gemini Live WebSocket."""
    escaped_url = escape(stream_url)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        "  <Connect>\n"
        f'    <Stream url="{escaped_url}">\n'
        f'      <Parameter name="vendor_name" value="{escape(vendor_name)}" />\n'
        f'      <Parameter name="item" value="{escape(item)}" />\n'
        f'      <Parameter name="qty" value="{qty:g}" />\n'
        f'      <Parameter name="unit" value="{escape(unit)}" />\n'
        f'      <Parameter name="target_price" value="{target_price:g}" />\n'
        f'      <Parameter name="walk_away_price" value="{walk_away_price:g}" />\n'
        f'      <Parameter name="language" value="{escape(language)}" />\n'
        "    </Stream>\n"
        "  </Connect>\n"
        "</Response>"
    )


async def place_outbound_twilio_call(
    to_number: str,
    vendor_name: str,
    item: str,
    qty: float,
    unit: str,
    target_price: float,
    walk_away_price: float,
    language: str,
) -> dict[str, str]:
    """Place an outbound phone call via Twilio REST API connected to Gemini 4 Live."""
    if not (
        settings.twilio_account_sid
        and settings.twilio_auth_token
        and settings.twilio_from_number
        and settings.public_base_url
    ):
        raise RuntimeError(
            "Twilio outbound calling requires TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, "
            "TWILIO_FROM_NUMBER, and PUBLIC_BASE_URL in backend/.env."
        )

    base = settings.public_base_url.rstrip("/")
    query = urlencode(
        {
            "vendor_name": vendor_name,
            "item": item,
            "qty": qty,
            "unit": unit,
            "target_price": target_price,
            "walk_away_price": walk_away_price,
            "language": language,
        }
    )
    twiml_url = f"{base}/api/v1/telephony/twiml?{query}"

    url = (
        f"https://api.twilio.com/2010-04-01/Accounts/"
        f"{settings.twilio_account_sid}/Calls.json"
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            url,
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            data={
                "To": to_number,
                "From": settings.twilio_from_number,
                "Url": twiml_url,
                "Record": "true",
            },
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"Twilio API error ({resp.status_code}): {resp.text}")
    data = resp.json()
    return {"call_sid": str(data.get("sid", "")), "status": str(data.get("status", "queued"))}
