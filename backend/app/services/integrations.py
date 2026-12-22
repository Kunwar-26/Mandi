from __future__ import annotations

import csv
import io
import re
from urllib.parse import quote
from xml.sax.saxutils import escape

import httpx

from app.core.config import settings
from app.schemas.integrations import (
    AccountingExportRequest,
    POSSaleItem,
    RequisitionSuggestion,
)
from app.services.audit import DEFAULT_BENCHMARKS_INR
from app.services.normalizer import resolve_canonical_sku
from app.services.phase2 import _MEM_RECIPES
from app.services.phase3 import _MEM_BATCHES

SAMPLE_POS_SALES: list[POSSaleItem] = [
    POSSaleItem(dish_name="Butter Chicken Bowl", qty_sold=65),
    POSSaleItem(dish_name="Tandoori Paneer Kathi Roll", qty_sold=90),
]


def compute_smart_requisition(sales: list[POSSaleItem]) -> list[RequisitionSuggestion]:
    """Multiply POS dish sales through recipe BOMs and subtract current stock."""
    recipe_by_name = {r.dish_name.lower(): r for r in _MEM_RECIPES.values()}
    consumed: dict[str, tuple[str, float]] = {}

    for sale in sales:
        recipe = recipe_by_name.get(sale.dish_name.lower())
        if not recipe or sale.qty_sold <= 0:
            continue
        for ing in recipe.ingredients:
            prev_qty = consumed.get(ing.ingredient_name, (ing.unit, 0.0))[1]
            consumed[ing.ingredient_name] = (
                ing.unit,
                round(prev_qty + ing.qty_per_dish * sale.qty_sold, 3),
            )

    stock_map: dict[str, float] = {}
    for batch in _MEM_BATCHES:
        name = batch["ingredient_name"]
        stock_map[name] = stock_map.get(name, 0.0) + float(batch["qty_remaining"])

    suggestions: list[RequisitionSuggestion] = []
    for ing_name, (unit, used_qty) in consumed.items():
        on_hand = round(stock_map.get(ing_name, 0.0), 3)
        # Target 1.5 days buffer minus stock on hand
        reorder_qty = round(max(0.0, used_qty * 1.5 - on_hand), 2)
        unit_price = DEFAULT_BENCHMARKS_INR.get(ing_name, 100.0)
        suggestions.append(
            RequisitionSuggestion(
                ingredient_name=ing_name,
                unit=unit,  # type: ignore[arg-type]
                consumed_qty=used_qty,
                stock_on_hand=on_hand,
                suggested_order_qty=reorder_qty,
                estimated_unit_price=unit_price,
                estimated_cost=round(reorder_qty * unit_price, 2),
            )
        )

    return sorted(suggestions, key=lambda s: s.estimated_cost, reverse=True)


def generate_tally_xml(payload: AccountingExportRequest) -> str:
    """Render a TallyPrime-compatible Purchase Voucher XML."""
    vendor = escape(payload.vendor_name)
    inv_no = escape(payload.invoice_number or "MANDI-INV")
    inv_date = escape((payload.invoice_date or "2026-12-21").replace("-", ""))

    ledger_entries = []
    for item in payload.items:
        name = escape(item.canonical_name)
        ledger_entries.append(
            f"""        <ALLLEDGERENTRIES.LIST>
          <LEDGERNAME>{name}</LEDGERNAME>
          <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
          <AMOUNT>-{item.line_total:.2f}</AMOUNT>
        </ALLLEDGERENTRIES.LIST>"""
        )

    items_xml = "\n".join(ledger_entries)
    return f"""<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Import Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <IMPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Vouchers</REPORTNAME>
      </REQUESTDESC>
      <REQUESTDATA>
        <TALLYMESSAGE xmlns:UDF="TallyUDF">
          <VOUCHER VCHTYPE="Purchase" ACTION="Create">
            <DATE>{inv_date}</DATE>
            <VOUCHERNUMBER>{inv_no}</VOUCHERNUMBER>
            <PARTYLEDGERNAME>{vendor}</PARTYLEDGERNAME>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>{vendor}</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{payload.total_amount:.2f}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
{items_xml}
          </VOUCHER>
        </TALLYMESSAGE>
      </REQUESTDATA>
    </IMPORTDATA>
  </BODY>
</ENVELOPE>"""


def generate_zoho_csv(payload: AccountingExportRequest) -> str:
    """Render a Zoho Books compatible Bill import CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Vendor Name", "Bill Number", "Bill Date", "Item Name", "Quantity", "Rate", "Tax %", "Total"]
    )
    for item in payload.items:
        writer.writerow(
            [
                payload.vendor_name,
                payload.invoice_number or "MANDI-INV",
                payload.invoice_date or "2026-12-21",
                item.canonical_name,
                item.normalized_base_qty,
                item.normalized_unit_price,
                item.gst_rate,
                item.line_total,
            ]
        )
    return buf.getvalue()


_WHATSAPP_ITEM_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|kgs|l|ltr|pcs|peti|bori|tin)?\s+([a-zA-Z\s]+)",
    re.IGNORECASE,
)


def parse_whatsapp_order_message(text: str) -> dict[str, object]:
    """Parse an owner's WhatsApp order message into structured items and reply text."""
    parsed_items = []
    for part in re.split(r"[,;\n]+", text):
        m = _WHATSAPP_ITEM_RE.search(part.strip())
        if not m:
            continue
        qty = float(m.group(1))
        unit = (m.group(2) or "pcs").lower()
        raw_item = m.group(3).strip()
        canonical, default_unit = resolve_canonical_sku(raw_item)
        parsed_items.append(
            {
                "ingredient_name": canonical,
                "qty": qty,
                "unit": unit if unit != "pcs" else default_unit,
            }
        )

    if not parsed_items:
        return {
            "parsed_items": [],
            "reply": (
                "Send your order like: '20 kg onion, 10 kg butter, 2 tin oil' "
                "and I will prepare supplier POs for your approval."
            ),
        }

    summary = ", ".join(
        f"{i['qty']:g} {i['unit']} {i['ingredient_name']}" for i in parsed_items
    )
    return {
        "parsed_items": parsed_items,
        "reply": f"Got it. Prepared draft PO for: {summary}. Reply YES to dispatch to your suppliers.",
    }


def parse_vendor_whatsapp_reply(text: str) -> dict[str, object]:
    """Parse a supplier's WhatsApp reply into intent, quoted price, and delivery ETA."""
    lower = text.lower()
    price_match = re.search(
        r"(?:₹|rs\.?|inr|rate|price|@)\s*(\d{2,5}(?:\.\d{1,2})?)"
        r"|(\d{2,5}(?:\.\d{1,2})?)\s*(?:/|per\s+)(?:kg|l|ltr|pcs|tin|bori)\b",
        text,
        re.IGNORECASE,
    )
    raw_price = (price_match.group(1) or price_match.group(2)) if price_match else None
    quoted_price = float(raw_price) if raw_price else None
    eta_match = re.search(
        r"\b(morning|evening|tomorrow|today|kal|subah|\d{1,2}\s*(?:am|pm|baje))\b",
        text,
        re.IGNORECASE,
    )
    delivery_eta = eta_match.group(1) if eta_match else None

    if any(w in lower for w in ("no", "nahi", "out of stock", "not available", "cancel")):
        intent = "rejected"
    elif quoted_price is not None and any(
        w in lower for w in ("rate", "price", "₹", "rs", "/kg", "/l", "best", "final")
    ):
        intent = "counter_quote"
    elif any(w in lower for w in ("yes", "ok", "haan", "confirm", "done", "bhej", "sending", "sure")):
        intent = "confirmed"
    elif quoted_price is not None:
        intent = "counter_quote"
    else:
        intent = "message"

    return {
        "intent": intent,
        "quoted_unit_price": quoted_price,
        "delivery_eta": delivery_eta,
    }


async def dispatch_whatsapp_message(phone_number: str, message_text: str) -> dict[str, str]:
    """Send a WhatsApp message via Meta Cloud API if configured, else return a wa.me fallback."""
    digits = re.sub(r"\D", "", phone_number or "")
    wa_me_url = f"https://wa.me/{digits}?text={quote(message_text)}"
    if settings.whatsapp_access_token and settings.whatsapp_phone_number_id and digits:
        url = f"https://graph.facebook.com/v21.0/{settings.whatsapp_phone_number_id}/messages"
        headers = {
            "Authorization": f"Bearer {settings.whatsapp_access_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "messaging_product": "whatsapp",
            "to": digits,
            "type": "text",
            "text": {"body": message_text},
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code >= 400:
                raise RuntimeError(f"WhatsApp Cloud API error ({resp.status_code}): {resp.text}")
        return {"mode": "meta_api", "status": "sent", "wa_me_url": wa_me_url}

    return {"mode": "wa_me_fallback", "status": "sent", "wa_me_url": wa_me_url}
