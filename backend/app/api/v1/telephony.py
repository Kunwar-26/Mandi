from __future__ import annotations

import asyncio
import base64
import contextlib
import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import Response
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.api.v1.voice import build_negotiation_prompt, parse_quote_from_transcript
from app.core.auth import get_current_outlet_id
from app.core.config import settings
from app.schemas.voice import TranscriptTurn, VoiceCallCreate
from app.services.repository import save_voice_call, update_voice_call_by_sid
from app.services.telephony import (
    build_twiml_stream_response,
    downsample_24k_to_8k,
    pcm16_to_ulaw,
    place_outbound_twilio_call,
    ulaw_to_pcm16,
)

router = APIRouter(prefix="/telephony", tags=["telephony"])


class OutboundCallRequest(BaseModel):
    to_number: str = Field(..., min_length=6)
    vendor_name: str = "Gupta Dairy & Wholesale Traders"
    item: str = "Amul Butter"
    qty: float = Field(default=20.0, gt=0)
    unit: str = "kg"
    target_price: float = Field(default=520.0, gt=0)
    walk_away_price: float = Field(default=545.0, gt=0)
    language: str = "Hinglish"


@router.post("/call")
async def trigger_outbound_call(
    payload: OutboundCallRequest,
    outlet_id: Annotated[str, Depends(get_current_outlet_id)],
) -> dict[str, str]:
    """Place an outbound Twilio phone call bridged to Gemini 4 Live."""
    try:
        result = await place_outbound_twilio_call(
            to_number=payload.to_number,
            vendor_name=payload.vendor_name,
            item=payload.item,
            qty=payload.qty,
            unit=payload.unit,
            target_price=payload.target_price,
            walk_away_price=payload.walk_away_price,
            language=payload.language,
        )
        save_voice_call(
            VoiceCallCreate(
                vendor_name=payload.vendor_name,
                to_number=payload.to_number,
                channel="twilio",
                item=payload.item,
                qty=payload.qty,
                unit=payload.unit,
                target_price=payload.target_price,
                walk_away_price=payload.walk_away_price,
                language=payload.language,
                status="initiated",
                twilio_call_sid=result.get("call_sid"),
                summary=f"Outbound call initiated to {payload.vendor_name} ({payload.to_number}).",
            ),
            outlet_id=outlet_id,
        )
        return result
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.api_route("/twiml", methods=["GET", "POST"])
async def twiml_webhook(
    vendor_name: str = Query(default="Gupta Dairy"),
    item: str = Query(default="Amul Butter"),
    qty: float = Query(default=20.0),
    unit: str = Query(default="kg"),
    target_price: float = Query(default=520.0),
    walk_away_price: float = Query(default=545.0),
    language: str = Query(default="Hinglish"),
) -> Response:
    """Return TwiML instructing Twilio to open a bidirectional Media Stream."""
    base = settings.public_base_url.rstrip("/") or "https://localhost:8000"
    ws_base = base.replace("https://", "wss://").replace("http://", "ws://")
    stream_url = f"{ws_base}/api/v1/telephony/twilio/stream"
    xml = build_twiml_stream_response(
        stream_url=stream_url,
        vendor_name=vendor_name,
        item=item,
        qty=qty,
        unit=unit,
        target_price=target_price,
        walk_away_price=walk_away_price,
        language=language,
    )
    return Response(content=xml, media_type="application/xml")


@router.websocket("/twilio/stream")
async def twilio_media_stream(websocket: WebSocket) -> None:
    """Bridge Twilio Media Streams (8kHz mu-law) <-> Gemini 4 Live (8kHz PCM in, 24kHz out)."""
    await websocket.accept()
    if not settings.gemini_api_key:
        await websocket.close()
        return

    stream_sid = ""
    call_sid = ""
    params: dict[str, str] = {}

    # Wait for Twilio's `start` event to get streamSid, callSid and customParameters
    try:
        while True:
            raw = await websocket.receive_text()
            event = json.loads(raw)
            if event.get("event") == "start":
                start_info = event.get("start", {})
                stream_sid = start_info.get("streamSid", "")
                call_sid = start_info.get("callSid", "")
                params = start_info.get("customParameters", {})
                break
    except WebSocketDisconnect:
        return

    vendor_name = params.get("vendor_name", "Supplier")
    item = params.get("item", "Amul Butter")
    qty = float(params.get("qty", "20"))
    unit = params.get("unit", "kg")
    target_price = float(params.get("target_price", "520"))
    walk_away_price = float(params.get("walk_away_price", "545"))
    language = params.get("language", "Hinglish")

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
    transcript_turns: list[TranscriptTurn] = []

    try:
        async with client.aio.live.connect(model="gemini-4-live", config=config) as session:
            await session.send_realtime_input(
                text=f"Start the phone call now by greeting {vendor_name} and asking for their rate."
            )

            async def twilio_to_gemini() -> None:
                try:
                    while True:
                        raw = await websocket.receive_text()
                        evt = json.loads(raw)
                        kind = evt.get("event")
                        if kind == "media":
                            payload = evt.get("media", {}).get("payload")
                            if payload:
                                ulaw = base64.b64decode(payload)
                                pcm_8k = ulaw_to_pcm16(ulaw)
                                await session.send_realtime_input(
                                    audio=types.Blob(data=pcm_8k, mime_type="audio/pcm;rate=8000")
                                )
                        elif kind == "stop":
                            return
                except WebSocketDisconnect:
                    return

            async def gemini_to_twilio() -> None:
                while True:
                    async for response in session.receive():
                        content = response.server_content
                        if not content:
                            continue
                        if content.interrupted and stream_sid:
                            await websocket.send_json({"event": "clear", "streamSid": stream_sid})
                        if content.input_transcription and content.input_transcription.text:
                            transcript_turns.append(
                                TranscriptTurn(
                                    speaker="supplier",
                                    text=content.input_transcription.text,
                                )
                            )
                        if content.output_transcription and content.output_transcription.text:
                            transcript_turns.append(
                                TranscriptTurn(
                                    speaker="mandi",
                                    text=content.output_transcription.text,
                                )
                            )
                        if content.model_turn and content.model_turn.parts:
                            for part in content.model_turn.parts:
                                if part.inline_data and part.inline_data.data and stream_sid:
                                    pcm_8k = downsample_24k_to_8k(part.inline_data.data)
                                    ulaw = pcm16_to_ulaw(pcm_8k)
                                    b64 = base64.b64encode(ulaw).decode("ascii")
                                    await websocket.send_json(
                                        {
                                            "event": "media",
                                            "streamSid": stream_sid,
                                            "media": {"payload": b64},
                                        }
                                    )

            t_in = asyncio.create_task(twilio_to_gemini())
            t_out = asyncio.create_task(gemini_to_twilio())
            done, pending = await asyncio.wait(
                {t_in, t_out}, return_when=asyncio.FIRST_COMPLETED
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
    finally:
        if call_sid:
            transcript_text = "\n".join(
                f"{'Mandi' if t.speaker == 'mandi' else 'Supplier'}: {t.text}"
                for t in transcript_turns
            )
            extracted = parse_quote_from_transcript(
                vendor_name=vendor_name,
                item=item,
                unit=unit,
                transcript=transcript_text,
            )
            update_voice_call_by_sid(
                call_sid,
                status="completed",
                quoted_unit_price=extracted.quoted_unit_price,
                delivery_eta=extracted.delivery_eta,
                summary=extracted.summary,
                transcript=transcript_turns,
            )
