from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import re
from typing import Annotated

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types
from pydantic import BaseModel

from app.core.auth import get_current_outlet_id
from app.core.config import settings
from app.schemas.voice import VoiceCallCreate, VoiceCallRead
from app.services.repository import list_voice_calls, save_voice_call

router = APIRouter(prefix="/voice", tags=["voice"])


class QuoteExtractRequest(BaseModel):
    vendor_name: str
    item: str
    unit: str
    transcript: str


class QuoteExtractResponse(BaseModel):
    quoted_unit_price: float | None = None
    delivery_eta: str | None = None
    summary: str


def build_negotiation_prompt(
    vendor_name: str,
    item: str,
    qty: float,
    unit: str,
    target_price: float,
    walk_away_price: float,
    language: str,
) -> str:
    opening_ask = round(target_price * 0.94, 1)
    return (
        f"You are मंडी (spelled phonetically 'Mundee', rhyming with 'Sunday'—say 'Mun-dee', "
        f"NEVER 'Man-dee'), a polite, street-smart AI purchasing assistant calling {vendor_name} "
        f"on behalf of a small restaurant kitchen.\n"
        f"Order: {qty:g} {unit} of {item}.\n"
        f"Target rate: ₹{target_price:.0f}/{unit} (open around ₹{opening_ask:.0f}/{unit}).\n"
        f"Walk-away ceiling: ₹{walk_away_price:.0f}/{unit}.\n"
        f"Preferred language: {language} (speak with a natural Indian accent in Hinglish/Hindi).\n"
        "Non-negotiable rules:\n"
        "1. In your very first greeting, say 'Namaste, main मंडी (Mun-dee) se bol rahi hoon' and "
        "disclose clearly that you are an AI purchasing assistant calling on behalf of the kitchen, "
        "and ask if it is okay to record/continue.\n"
        "2. Keep responses short, natural, and conversational (1-2 sentences per turn, like a real "
        "phone call).\n"
        "3. Never commit money or confirm a final order—say you will share the final quote with "
        "the owner for approval."
    )


@router.websocket("/negotiate")
async def voice_negotiate_ws(
    websocket: WebSocket,
    vendor_name: str = "Gupta Dairy",
    item: str = "Amul Butter",
    qty: float = 20.0,
    unit: str = "kg",
    target_price: float = 520.0,
    walk_away_price: float = 545.0,
    language: str = "Hinglish",
) -> None:
    """Bidirectional WebSocket bridge between browser mic/speaker and Gemini 4 Live."""
    await websocket.accept()

    if not settings.gemini_api_key:
        await websocket.send_json(
            {"type": "error", "message": "GEMINI_API_KEY is not configured on the backend."}
        )
        await websocket.close()
        return

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options={"api_version": "v1beta"},
    )
    sys_prompt = build_negotiation_prompt(
        vendor_name=vendor_name,
        item=item,
        qty=qty,
        unit=unit,
        target_price=target_price,
        walk_away_price=walk_away_price,
        language=language,
    )
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        speech_config=types.SpeechConfig(
            language_code="en-IN" if language == "English" else "hi-IN"
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
        system_instruction=types.Content(parts=[types.Part(text=sys_prompt)]),
    )

    try:
        async with client.aio.live.connect(model="gemini-4-live", config=config) as session:
            await websocket.send_json({"type": "ready", "model": "gemini-4-live"})
            # Trigger Mandi's opening disclosure & ask
            await session.send_realtime_input(
                text=f"Start the call now by greeting {vendor_name} and asking for their rate."
            )

            async def forward_from_browser() -> None:
                try:
                    while True:
                        raw = await websocket.receive_text()
                        msg = json.loads(raw)
                        kind = msg.get("type")
                        if kind == "audio" and msg.get("data"):
                            pcm = base64.b64decode(msg["data"])
                            await session.send_realtime_input(
                                audio=types.Blob(data=pcm, mime_type="audio/pcm;rate=16000")
                            )
                        elif kind == "text" and msg.get("text"):
                            await session.send_realtime_input(text=msg["text"])
                except WebSocketDisconnect:
                    return

            async def forward_from_gemini() -> None:
                while True:
                    async for response in session.receive():
                        content = response.server_content
                        if not content:
                            continue
                        if content.interrupted:
                            await websocket.send_json({"type": "interrupted"})
                        if content.input_transcription and content.input_transcription.text:
                            await websocket.send_json(
                                {
                                    "type": "transcript",
                                    "speaker": "supplier",
                                    "text": content.input_transcription.text,
                                }
                            )
                        if content.output_transcription and content.output_transcription.text:
                            await websocket.send_json(
                                {
                                    "type": "transcript",
                                    "speaker": "mandi",
                                    "text": content.output_transcription.text,
                                }
                            )
                        if content.model_turn and content.model_turn.parts:
                            for part in content.model_turn.parts:
                                if part.inline_data and part.inline_data.data:
                                    b64 = base64.b64encode(part.inline_data.data).decode("ascii")
                                    await websocket.send_json({"type": "audio", "data": b64})

            browser_task = asyncio.create_task(forward_from_browser())
            gemini_task = asyncio.create_task(forward_from_gemini())
            done, pending = await asyncio.wait(
                {browser_task, gemini_task},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
            for task in done:
                with contextlib.suppress(WebSocketDisconnect, asyncio.CancelledError):
                    await task
    except WebSocketDisconnect:
        return
    except Exception as exc:  # noqa: BLE001
        with contextlib.suppress(Exception):
            await websocket.send_json({"type": "error", "message": str(exc)})
            await websocket.close()


def parse_quote_from_transcript(
    vendor_name: str,
    item: str,
    unit: str,
    transcript: str,
) -> QuoteExtractResponse:
    """Extract the final quoted unit price and delivery ETA from a call transcript."""
    matches = re.findall(
        r"(?:₹|rs\.?|inr)?\s*(\d{2,5}(?:\.\d{1,2})?)", transcript, re.IGNORECASE
    )
    quoted_price = float(matches[-1]) if matches else None
    eta_match = re.search(
        r"\b(morning|evening|tomorrow|today|\d{1,2}\s*(?:am|pm))\b",
        transcript,
        re.IGNORECASE,
    )
    eta = eta_match.group(1) if eta_match else "Tomorrow morning"
    summary = (
        f"{vendor_name} quoted ₹{quoted_price:.2f}/{unit} for {item} ({eta})."
        if quoted_price is not None
        else f"Call with {vendor_name} completed; no explicit price detected."
    )
    return QuoteExtractResponse(quoted_unit_price=quoted_price, delivery_eta=eta, summary=summary)


@router.post("/extract-quote", response_model=QuoteExtractResponse)
async def extract_quote_from_transcript(payload: QuoteExtractRequest) -> QuoteExtractResponse:
    """Extract the final quoted unit price and delivery ETA from a call transcript."""
    return parse_quote_from_transcript(
        vendor_name=payload.vendor_name,
        item=payload.item,
        unit=payload.unit,
        transcript=payload.transcript,
    )


@router.get("/calls", response_model=list[VoiceCallRead])
async def get_voice_calls(
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> list[VoiceCallRead]:
    """List saved voice negotiation calls for the active outlet."""
    return list_voice_calls(outlet_id=outlet_id)


@router.post("/calls", response_model=VoiceCallRead)
async def create_voice_call_log(
    payload: VoiceCallCreate,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> VoiceCallRead:
    """Persist a voice negotiation call, transcript, and auto-extracted quote."""
    if payload.transcript and payload.quoted_unit_price is None:
        transcript_text = "\n".join(
            f"{'Mandi' if t.speaker == 'mandi' else 'Supplier'}: {t.text}"
            for t in payload.transcript
        )
        extracted = parse_quote_from_transcript(
            vendor_name=payload.vendor_name,
            item=payload.item,
            unit=payload.unit,
            transcript=transcript_text,
        )
        payload = payload.model_copy(
            update={
                "quoted_unit_price": extracted.quoted_unit_price,
                "delivery_eta": payload.delivery_eta or extracted.delivery_eta,
                "summary": payload.summary or extracted.summary,
            }
        )
    return save_voice_call(payload=payload, outlet_id=outlet_id)
