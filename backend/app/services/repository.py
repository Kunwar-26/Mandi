from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings
from app.core.db import get_supabase_client
from app.schemas.invoice import InvoiceAuditResponse, InvoiceSummaryRead
from app.schemas.procurement import (
    POLineItem,
    POStatus,
    PurchaseOrderCreate,
    PurchaseOrderRead,
    VendorCreate,
    VendorRead,
)
from app.schemas.voice import TranscriptTurn, VoiceCallCreate, VoiceCallRead

DEFAULT_OUTLET_ID = "00000000-0000-0000-0000-000000000001"

# In-memory fallback store used when Supabase credentials are not configured locally.
_MEM_VENDORS: dict[str, VendorRead] = {
    "v-gupta": VendorRead(
        id="v-gupta",
        outlet_id=DEFAULT_OUTLET_ID,
        name="Gupta Dairy & Wholesale Traders",
        phone="+91 98110 44219",
        whatsapp_number="+91 98110 44219",
        gstin="07AABCG1234F1Z5",
        fssai_number="13324001000912",
        payment_terms_days=7,
        reliability_score=4.4,
        total_orders=14,
        avg_price_variance_pct=6.8,
    ),
    "v-azadpur": VendorRead(
        id="v-azadpur",
        outlet_id=DEFAULT_OUTLET_ID,
        name="Azadpur Fresh Produce Co.",
        phone="+91 98182 11045",
        whatsapp_number="+91 98182 11045",
        gstin="07AADCA8821K1Z2",
        fssai_number="13323005000411",
        payment_terms_days=3,
        reliability_score=4.8,
        total_orders=22,
        avg_price_variance_pct=1.2,
    ),
}
_MEM_POS: dict[str, PurchaseOrderRead] = {}
_MEM_INVOICES: list[InvoiceSummaryRead] = []
_MEM_VOICE_CALLS: list[VoiceCallRead] = []


def is_supabase_configured() -> bool:
    return bool(settings.supabase_url and settings.supabase_service_role_key)


def format_po_message(
    vendor_name: str,
    items: list[POLineItem],
    total_estimated: float,
    delivery_note: str | None = None,
) -> str:
    """Format a clean WhatsApp/email Purchase Order message."""
    lines = [
        f"• {item.ingredient_name}: {item.qty:g} {item.unit} @ ₹{item.expected_unit_price:.2f}"
        for item in items
    ]
    note_line = f"\nNote: {delivery_note}" if delivery_note else ""
    return (
        f"Namaste {vendor_name} ji,\n"
        "Please confirm this Purchase Order:\n\n"
        + "\n".join(lines)
        + f"\n\nEstimated Total: ₹{total_estimated:,.2f}{note_line}\n"
        "Please reply to confirm availability & delivery time."
    )


def get_historical_benchmarks(outlet_id: str = DEFAULT_OUTLET_ID) -> dict[str, float]:
    """Fetch latest historical base-unit prices per canonical ingredient from Supabase."""
    if not is_supabase_configured():
        return {}
    try:
        client = get_supabase_client()
        resp = (
            client.table("price_history")
            .select("unit_price_base, canonical_ingredients(name)")
            .eq("outlet_id", outlet_id)
            .order("recorded_at", desc=True)
            .limit(200)
            .execute()
        )
        benchmarks: dict[str, float] = {}
        for row in resp.data or []:
            ing = row.get("canonical_ingredients") or {}
            name = ing.get("name")
            price = row.get("unit_price_base")
            if name and price is not None and name not in benchmarks:
                benchmarks[name] = float(price)
        return benchmarks
    except (RuntimeError, KeyError, TypeError, ValueError):
        return {}


def list_invoices(outlet_id: str = DEFAULT_OUTLET_ID) -> list[InvoiceSummaryRead]:
    """Return recent audited invoices for the active outlet."""
    if not is_supabase_configured():
        return list(reversed(_MEM_INVOICES))

    client = get_supabase_client()
    resp = (
        client.table("invoices")
        .select("id, invoice_number, invoice_date, total_amount, status, created_at, vendors(name)")
        .eq("outlet_id", outlet_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    items: list[InvoiceSummaryRead] = []
    for row in resp.data or []:
        vendor_info = row.get("vendors") or {}
        items.append(
            InvoiceSummaryRead(
                id=row["id"],
                vendor_name=vendor_info.get("name") or "Supplier",
                invoice_number=row.get("invoice_number"),
                invoice_date=row.get("invoice_date"),
                total_amount=float(row.get("total_amount") or 0.0),
                status=row.get("status") or "audited",
                created_at=row.get("created_at"),
            )
        )
    return items


def persist_audit_result(
    audit: InvoiceAuditResponse, outlet_id: str = DEFAULT_OUTLET_ID
) -> None:
    """Persist audited invoice, line items, and price history to Supabase when configured."""
    if not is_supabase_configured():
        _MEM_INVOICES.append(
            InvoiceSummaryRead(
                id=f"inv-{uuid.uuid4().hex[:8]}",
                vendor_name=audit.vendor_name,
                invoice_number=audit.invoice_number,
                invoice_date=audit.invoice_date,
                total_amount=audit.total_amount,
                status="audited",
            )
        )
        return
    client = get_supabase_client()

    # Ensure default outlet exists
    client.table("outlets").upsert(
        {"id": outlet_id, "name": "Demo Kitchen", "business_type": "restaurant"},
        on_conflict="id",
    ).execute()

    # Upsert vendor by name within outlet
    existing_vendor = (
        client.table("vendors")
        .select("id")
        .eq("outlet_id", outlet_id)
        .eq("name", audit.vendor_name)
        .limit(1)
        .execute()
    )
    if existing_vendor.data:
        vendor_id = existing_vendor.data[0]["id"]
    else:
        v_resp = (
            client.table("vendors")
            .insert(
                {
                    "outlet_id": outlet_id,
                    "name": audit.vendor_name,
                    "phone": audit.vendor_phone,
                    "whatsapp_number": audit.vendor_phone,
                    "gstin": audit.vendor_gstin,
                }
            )
            .execute()
        )
        vendor_id = v_resp.data[0]["id"]

    inv_resp = (
        client.table("invoices")
        .insert(
            {
                "outlet_id": outlet_id,
                "vendor_id": vendor_id,
                "invoice_number": audit.invoice_number,
                "invoice_date": audit.invoice_date,
                "total_amount": audit.total_amount,
                "status": "audited",
            }
        )
        .execute()
    )
    invoice_id = inv_resp.data[0]["id"]

    for item in audit.items:
        ing_resp = (
            client.table("canonical_ingredients")
            .upsert(
                {"name": item.canonical_name, "base_unit": item.base_unit},
                on_conflict="name",
            )
            .execute()
        )
        ing_id = ing_resp.data[0]["id"]

        line_resp = (
            client.table("invoice_line_items")
            .insert(
                {
                    "invoice_id": invoice_id,
                    "raw_description": item.raw_description,
                    "raw_qty": item.raw_qty,
                    "raw_unit": item.raw_unit,
                    "unit_price": item.unit_price,
                    "normalized_base_qty": item.normalized_base_qty,
                    "normalized_unit_price": item.normalized_unit_price,
                    "gst_rate": item.gst_rate,
                    "line_total": item.line_total,
                    "price_creep_pct": item.price_creep_pct,
                }
            )
            .execute()
        )
        line_id = line_resp.data[0]["id"]

        client.table("price_history").insert(
            {
                "outlet_id": outlet_id,
                "vendor_id": vendor_id,
                "canonical_ingredient_id": ing_id,
                "invoice_line_item_id": line_id,
                "unit_price_base": item.normalized_unit_price,
            }
        ).execute()


def list_vendors(outlet_id: str = DEFAULT_OUTLET_ID) -> list[VendorRead]:
    if not is_supabase_configured():
        return list(_MEM_VENDORS.values())
    client = get_supabase_client()
    resp = client.table("vendors").select("*").eq("outlet_id", outlet_id).execute()
    return [
        VendorRead(
            id=row["id"],
            outlet_id=row["outlet_id"],
            name=row["name"],
            phone=row.get("phone"),
            whatsapp_number=row.get("whatsapp_number"),
            email=row.get("email"),
            gstin=row.get("gstin"),
            fssai_number=row.get("fssai_number"),
            payment_terms_days=row.get("payment_terms_days") or 0,
            reliability_score=float(row.get("reliability_score") or 5.0),
        )
        for row in (resp.data or [])
    ]


def create_vendor(payload: VendorCreate, outlet_id: str = DEFAULT_OUTLET_ID) -> VendorRead:
    if not is_supabase_configured():
        vid = f"v-{uuid.uuid4().hex[:8]}"
        vendor = VendorRead(id=vid, outlet_id=outlet_id, **payload.model_dump())
        _MEM_VENDORS[vid] = vendor
        return vendor
    client = get_supabase_client()
    client.table("outlets").upsert(
        {"id": outlet_id, "name": "Demo Kitchen", "business_type": "restaurant"},
        on_conflict="id",
    ).execute()
    resp = (
        client.table("vendors")
        .insert({"outlet_id": outlet_id, **payload.model_dump()})
        .execute()
    )
    row: dict[str, Any] = resp.data[0]
    return VendorRead(
        id=row["id"],
        outlet_id=row["outlet_id"],
        name=row["name"],
        phone=row.get("phone"),
        whatsapp_number=row.get("whatsapp_number"),
        email=row.get("email"),
        gstin=row.get("gstin"),
        fssai_number=row.get("fssai_number"),
        payment_terms_days=row.get("payment_terms_days") or 0,
        reliability_score=float(row.get("reliability_score") or 5.0),
    )


def list_purchase_orders(outlet_id: str = DEFAULT_OUTLET_ID) -> list[PurchaseOrderRead]:
    if not is_supabase_configured():
        return list(_MEM_POS.values())
    client = get_supabase_client()
    resp = (
        client.table("purchase_orders")
        .select("*, vendors(name, whatsapp_number)")
        .eq("outlet_id", outlet_id)
        .order("created_at", desc=True)
        .execute()
    )
    orders: list[PurchaseOrderRead] = []
    for row in resp.data or []:
        vendor_info = row.get("vendors") or {}
        orders.append(
            PurchaseOrderRead(
                id=row["id"],
                outlet_id=row["outlet_id"],
                vendor_id=row["vendor_id"],
                vendor_name=vendor_info.get("name", "Supplier"),
                vendor_whatsapp=vendor_info.get("whatsapp_number"),
                status=row["status"],
                channel=row["channel"],
                total_estimated=float(row.get("total_estimated") or 0.0),
                items=[],
                dispatch_message="",
            )
        )
    return orders


def create_purchase_order(
    payload: PurchaseOrderCreate, outlet_id: str = DEFAULT_OUTLET_ID
) -> PurchaseOrderRead:
    vendors = {v.id: v for v in list_vendors(outlet_id)}
    vendor = vendors.get(payload.vendor_id)
    if not vendor:
        raise ValueError(f"Vendor '{payload.vendor_id}' not found.")

    total_est = round(sum(item.qty * item.expected_unit_price for item in payload.items), 2)
    msg = format_po_message(vendor.name, payload.items, total_est, payload.delivery_note)

    if not is_supabase_configured():
        po_id = f"po-{uuid.uuid4().hex[:8]}"
        po = PurchaseOrderRead(
            id=po_id,
            outlet_id=outlet_id,
            vendor_id=vendor.id,
            vendor_name=vendor.name,
            vendor_whatsapp=vendor.whatsapp_number or vendor.phone,
            status="draft",
            channel=payload.channel,
            total_estimated=total_est,
            items=payload.items,
            dispatch_message=msg,
            delivery_note=payload.delivery_note,
        )
        _MEM_POS[po_id] = po
        return po

    client = get_supabase_client()
    resp = (
        client.table("purchase_orders")
        .insert(
            {
                "outlet_id": outlet_id,
                "vendor_id": vendor.id,
                "status": "draft",
                "channel": payload.channel,
                "total_estimated": total_est,
            }
        )
        .execute()
    )
    row = resp.data[0]
    return PurchaseOrderRead(
        id=row["id"],
        outlet_id=row["outlet_id"],
        vendor_id=vendor.id,
        vendor_name=vendor.name,
        vendor_whatsapp=vendor.whatsapp_number or vendor.phone,
        status=row["status"],
        channel=row["channel"],
        total_estimated=total_est,
        items=payload.items,
        dispatch_message=msg,
        delivery_note=payload.delivery_note,
    )


def update_purchase_order_status(po_id: str, status: POStatus) -> PurchaseOrderRead:
    if not is_supabase_configured():
        po = _MEM_POS.get(po_id)
        if not po:
            raise ValueError(f"Purchase order '{po_id}' not found.")
        updated = po.model_copy(update={"status": status})
        _MEM_POS[po_id] = updated
        return updated

    client = get_supabase_client()
    resp = (
        client.table("purchase_orders")
        .update({"status": status})
        .eq("id", po_id)
        .execute()
    )
    if not resp.data:
        raise ValueError(f"Purchase order '{po_id}' not found.")
    row = resp.data[0]
    vendor_resp = (
        client.table("vendors")
        .select("name, whatsapp_number")
        .eq("id", row["vendor_id"])
        .limit(1)
        .execute()
    )
    vendor_info = vendor_resp.data[0] if vendor_resp.data else {}
    return PurchaseOrderRead(
        id=row["id"],
        outlet_id=row["outlet_id"],
        vendor_id=row["vendor_id"],
        vendor_name=vendor_info.get("name") or "Supplier",
        vendor_whatsapp=vendor_info.get("whatsapp_number"),
        status=row["status"],
        channel=row["channel"],
        total_estimated=float(row.get("total_estimated") or 0.0),
        items=[],
        dispatch_message="",
    )


def _row_to_voice_call(row: dict[str, Any]) -> VoiceCallRead:
    raw_turns = row.get("transcript") or []
    turns = [
        TranscriptTurn(
            speaker="mandi" if t.get("speaker") == "mandi" else "supplier",
            text=str(t.get("text") or ""),
        )
        for t in raw_turns
        if isinstance(t, dict)
    ]
    return VoiceCallRead(
        id=str(row["id"]),
        outlet_id=str(row["outlet_id"]),
        vendor_name=row["vendor_name"],
        to_number=row.get("to_number"),
        channel=row.get("channel") or "simulator",
        item=row["item"],
        qty=float(row.get("qty") or 1),
        unit=row.get("unit") or "kg",
        target_price=float(row["target_price"]) if row.get("target_price") is not None else None,
        walk_away_price=(
            float(row["walk_away_price"]) if row.get("walk_away_price") is not None else None
        ),
        language=row.get("language") or "Hinglish",
        status=row.get("status") or "completed",
        twilio_call_sid=row.get("twilio_call_sid"),
        quoted_unit_price=(
            float(row["quoted_unit_price"]) if row.get("quoted_unit_price") is not None else None
        ),
        delivery_eta=row.get("delivery_eta"),
        summary=row.get("summary"),
        transcript=turns,
        created_at=row.get("created_at"),
    )


def list_voice_calls(outlet_id: str = DEFAULT_OUTLET_ID) -> list[VoiceCallRead]:
    """Return recent voice negotiation calls for the active outlet."""
    if not is_supabase_configured():
        return [c for c in reversed(_MEM_VOICE_CALLS) if c.outlet_id == outlet_id]

    client = get_supabase_client()
    resp = (
        client.table("voice_calls")
        .select("*")
        .eq("outlet_id", outlet_id)
        .order("created_at", desc=True)
        .limit(50)
        .execute()
    )
    return [_row_to_voice_call(row) for row in (resp.data or [])]


def save_voice_call(
    payload: VoiceCallCreate,
    outlet_id: str = DEFAULT_OUTLET_ID,
) -> VoiceCallRead:
    """Persist a voice negotiation call, transcript, and extracted quote."""
    if not is_supabase_configured():
        record = VoiceCallRead(
            id=f"call-{uuid.uuid4().hex[:8]}",
            outlet_id=outlet_id,
            created_at=datetime.now(UTC),
            **payload.model_dump(),
        )
        _MEM_VOICE_CALLS.append(record)
        return record

    client = get_supabase_client()
    row_data = {
        "outlet_id": outlet_id,
        "vendor_name": payload.vendor_name,
        "to_number": payload.to_number,
        "channel": payload.channel,
        "item": payload.item,
        "qty": payload.qty,
        "unit": payload.unit,
        "target_price": payload.target_price,
        "walk_away_price": payload.walk_away_price,
        "language": payload.language,
        "status": payload.status,
        "twilio_call_sid": payload.twilio_call_sid,
        "quoted_unit_price": payload.quoted_unit_price,
        "delivery_eta": payload.delivery_eta,
        "summary": payload.summary,
        "transcript": [t.model_dump() for t in payload.transcript],
    }
    resp = client.table("voice_calls").insert(row_data).execute()
    return _row_to_voice_call(resp.data[0])


def update_voice_call_by_sid(
    twilio_call_sid: str,
    *,
    status: str,
    quoted_unit_price: float | None = None,
    delivery_eta: str | None = None,
    summary: str | None = None,
    transcript: list[TranscriptTurn] | None = None,
) -> VoiceCallRead | None:
    """Update a Twilio voice call record when its media stream ends."""
    if not twilio_call_sid:
        return None

    if not is_supabase_configured():
        for idx, call in enumerate(_MEM_VOICE_CALLS):
            if call.twilio_call_sid == twilio_call_sid:
                updated = call.model_copy(
                    update={
                        "status": status,
                        "quoted_unit_price": quoted_unit_price,
                        "delivery_eta": delivery_eta,
                        "summary": summary,
                        "transcript": transcript if transcript is not None else call.transcript,
                    }
                )
                _MEM_VOICE_CALLS[idx] = updated
                return updated
        return None

    client = get_supabase_client()
    updates: dict[str, Any] = {
        "status": status,
        "quoted_unit_price": quoted_unit_price,
        "delivery_eta": delivery_eta,
        "summary": summary,
        "updated_at": datetime.now(UTC).isoformat(),
    }
    if transcript is not None:
        updates["transcript"] = [t.model_dump() for t in transcript]
    resp = (
        client.table("voice_calls")
        .update(updates)
        .eq("twilio_call_sid", twilio_call_sid)
        .execute()
    )
    if not resp.data:
        return None
    return _row_to_voice_call(resp.data[0])
