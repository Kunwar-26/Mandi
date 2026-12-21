from __future__ import annotations

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "benchmarks_in.json"


@dataclass(frozen=True)
class NormalizedResult:
    canonical_sku: str | None
    canonical_name: str
    base_unit: str
    normalized_quantity: float
    benchmark_inr: float | None


def load_benchmarks() -> dict[str, dict]:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


_PACK_PATTERN = re.compile(
    r"(?P<pack>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|gm|gms|l|ltr|ltrs|ml|pcs|pc|units?)"
    r"(?:\s*[x*]\s*(?P<mult>\d+(?:\.\d+)?))?",
    re.IGNORECASE,
)

_SIMPLE_UNIT_MAP = {
    "kg": ("kg", 1.0),
    "kgs": ("kg", 1.0),
    "g": ("kg", 0.001),
    "gm": ("kg", 0.001),
    "gms": ("kg", 0.001),
    "l": ("L", 1.0),
    "ltr": ("L", 1.0),
    "ltrs": ("L", 1.0),
    "litre": ("L", 1.0),
    "litres": ("L", 1.0),
    "ml": ("L", 0.001),
    "pc": ("unit", 1.0),
    "pcs": ("unit", 1.0),
    "unit": ("unit", 1.0),
    "units": ("unit", 1.0),
}


def _extract_pack_factor(text: str) -> tuple[str, float] | None:
    """Extract pack size in base units from strings like '500g x 20', '15kg tin', '10L jar'."""
    match = _PACK_PATTERN.search(text)
    if not match:
        return None
    size = float(match.group("pack"))
    unit_key = match.group("unit").lower()
    mult = float(match.group("mult") or 1.0)
    if unit_key not in _SIMPLE_UNIT_MAP:
        return None
    base_unit, scale = _SIMPLE_UNIT_MAP[unit_key]
    return base_unit, size * scale * mult


def normalize_quantity_and_unit(
    raw_name: str, quantity: float, raw_unit: str
) -> tuple[str, float]:
    """Convert Indian wholesale units (peti, bori, tin, 500g x 20, etc.) to base units."""
    unit_clean = raw_unit.strip().lower()

    if unit_clean in _SIMPLE_UNIT_MAP:
        base_unit, scale = _SIMPLE_UNIT_MAP[unit_clean]
        return base_unit, round(quantity * scale, 4)

    # Check if raw_unit or raw_name embeds pack sizing (e.g., "15kg tin", "500g x 20", "bori 50kg")
    for candidate in (raw_unit, raw_name):
        pack = _extract_pack_factor(candidate)
        if pack:
            base_unit, pack_in_base = pack
            return base_unit, round(quantity * pack_in_base, 4)

    # Common Indian wholesale containers without explicit weight in string
    if unit_clean in {"tin", "can", "jar"}:
        return "L", round(quantity * 15.0, 4)
    if unit_clean in {"bori", "sack", "bag"}:
        return "kg", round(quantity * 50.0, 4)
    if unit_clean in {"peti", "crate", "box", "carton"}:
        return "kg", round(quantity * 20.0, 4)

    return unit_clean or "unit", round(quantity, 4)


def match_canonical_sku(raw_name: str, benchmarks: dict[str, dict]) -> tuple[str | None, dict | None]:
    """Match messy vendor item text to a canonical SKU using longest-alias + fuzzy similarity."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", raw_name.lower()).strip()

    matched_sku: str | None = None
    matched_meta: dict | None = None
    matched_len = 0

    for sku, meta in benchmarks.items():
        for alias in meta.get("aliases", []):
            if alias in cleaned and len(alias) > matched_len:
                matched_len = len(alias)
                matched_sku = sku
                matched_meta = meta

    if matched_sku is not None:
        return matched_sku, matched_meta

    best_sku: str | None = None
    best_meta: dict | None = None
    best_score = 0.0

    for sku, meta in benchmarks.items():
        for alias in meta.get("aliases", []):
            score = SequenceMatcher(None, cleaned, alias).ratio()
            if score > best_score:
                best_score = score
                best_sku = sku
                best_meta = meta

    if best_score >= 0.58:
        return best_sku, best_meta
    return None, None


def normalize_line_item(raw_name: str, quantity: float, raw_unit: str) -> NormalizedResult:
    benchmarks = load_benchmarks()
    base_unit, norm_qty = normalize_quantity_and_unit(raw_name, quantity, raw_unit)
    sku, meta = match_canonical_sku(raw_name, benchmarks)

    if meta:
        return NormalizedResult(
            canonical_sku=sku,
            canonical_name=meta["canonical_name"],
            base_unit=meta["base_unit"],
            normalized_quantity=norm_qty,
            benchmark_inr=float(meta["benchmark_inr"]),
        )

    return NormalizedResult(
        canonical_sku=None,
        canonical_name=raw_name.strip(),
        base_unit=base_unit,
        normalized_quantity=norm_qty,
        benchmark_inr=None,
    )
