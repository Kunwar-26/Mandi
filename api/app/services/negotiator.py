from __future__ import annotations

import urllib.parse
from typing import Literal

from app.schemas import AuditedLineItem


def build_negotiation_draft(
    vendor_name: str,
    items: list[AuditedLineItem],
    vendor_phone: str | None = None,
    tone: Literal["professional", "warm", "hinglish"] = "professional",
) -> tuple[str, str | None]:
    flagged = [i for i in items if i.status in {"overpriced", "math_error"}]

    if not flagged:
        msg = (
            f"Hi {vendor_name} team, thanks for the latest bill—all rates and totals look aligned. "
            "Please share your best monthly rate card if we increase order frequency next week."
        )
    else:
        lines: list[str] = []
        for item in flagged:
            if item.status == "math_error":
                lines.append(
                    f"- {item.canonical_name}: billed ₹{item.line_total_inr:,.0f}, "
                    f"expected ₹{item.expected_line_total_inr:,.0f} (diff ₹{item.math_discrepancy_inr:,.0f})"
                )
            else:
                lines.append(
                    f"- {item.canonical_name}: billed ₹{item.billed_rate_per_base_unit:,.0f}/{item.base_unit}, "
                    f"market benchmark is ₹{item.benchmark_rate_per_base_unit:,.0f}/{item.base_unit}"
                )
        bullet_block = "\n".join(lines)

        if tone == "hinglish":
            msg = (
                f"Namaste {vendor_name} ji,\n"
                "Aapka latest bill check kiya. Hum regular order de rahe hain aur prompt UPI payment karte hain, "
                "par in items ka rate thoda high lag raha hai:\n"
                f"{bullet_block}\n"
                "Kya aap next dispatch se yeh rates match kar sakte hain? Hum monthly volume badhane ke liye ready hain."
            )
        elif tone == "warm":
            msg = (
                f"Hi {vendor_name} team,\n"
                "We really value working with you and want to consolidate more of our regular kitchen orders with you. "
                "While reviewing the latest invoice, we noticed a few items slightly above market:\n"
                f"{bullet_block}\n"
                "Could you match the target rates above from our next order? Happy to commit to weekly recurring quantities."
            )
        else:
            msg = (
                f"Hello {vendor_name} team,\n"
                "Thank you for the recent supply. Upon auditing our latest invoice against current wholesale benchmarks, "
                "we flagged the following items:\n"
                f"{bullet_block}\n"
                "Given our recurring weekly volume and prompt payment terms, please confirm if you can revise these to the benchmark rates."
            )

    wa_url: str | None = None
    encoded = urllib.parse.quote(msg)
    if vendor_phone:
        digits = "".join(ch for ch in vendor_phone if ch.isdigit())
        if len(digits) == 10:
            digits = "91" + digits
        wa_url = f"https://wa.me/{digits}?text={encoded}"
    else:
        wa_url = f"https://wa.me/?text={encoded}"

    return msg, wa_url
