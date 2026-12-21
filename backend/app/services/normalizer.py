import re
from dataclasses import dataclass
from typing import Literal

BaseUnit = Literal["kg", "L", "pcs"]

# Direct unit conversion factors to canonical base units
UNIT_CONVERSIONS: dict[str, tuple[BaseUnit, float]] = {
    "kg": ("kg", 1.0),
    "kgs": ("kg", 1.0),
    "kilogram": ("kg", 1.0),
    "kilograms": ("kg", 1.0),
    "g": ("kg", 0.001),
    "gm": ("kg", 0.001),
    "gms": ("kg", 0.001),
    "gram": ("kg", 0.001),
    "grams": ("kg", 0.001),
    "quintal": ("kg", 100.0),
    "qtl": ("kg", 100.0),
    "ton": ("kg", 1000.0),
    "mt": ("kg", 1000.0),
    "l": ("L", 1.0),
    "ltr": ("L", 1.0),
    "ltrs": ("L", 1.0),
    "liter": ("L", 1.0),
    "litre": ("L", 1.0),
    "liters": ("L", 1.0),
    "litres": ("L", 1.0),
    "ml": ("L", 0.001),
    "pcs": ("pcs", 1.0),
    "pc": ("pcs", 1.0),
    "piece": ("pcs", 1.0),
    "pieces": ("pcs", 1.0),
    "nos": ("pcs", 1.0),
    "unit": ("pcs", 1.0),
    "units": ("pcs", 1.0),
    "pkt": ("pcs", 1.0),
    "packet": ("pcs", 1.0),
    "doz": ("pcs", 12.0),
    "dozen": ("pcs", 12.0),
}

# Common Indian food-service SKU aliases -> (canonical_name, default_base_unit)
CANONICAL_ALIASES: list[tuple[tuple[str, ...], str, BaseUnit]] = [
    (("amul", "btr"), "Amul Butter", "kg"),
    (("amul", "butter"), "Amul Butter", "kg"),
    (("dairy", "block"), "Amul Butter", "kg"),
    (("butter",), "Butter", "kg"),
    (("onion", "pyaz", "kanda"), "Red Onion", "kg"),
    (("tomato", "tamatar"), "Tomato", "kg"),
    (("potato", "aloo"), "Potato", "kg"),
    (("sunflower", "oil"), "Refined Sunflower Oil", "L"),
    (("palm", "oil"), "Refined Palm Oil", "L"),
    (("mustard", "oil", "sarson"), "Mustard Oil", "L"),
    (("refined", "oil"), "Refined Cooking Oil", "L"),
    (("paneer",), "Fresh Paneer", "kg"),
    (("milk", "doodh"), "Full Cream Milk", "L"),
    (("cheese", "mozzarella"), "Mozzarella Cheese", "kg"),
    (("atta", "wheat"), "Whole Wheat Atta", "kg"),
    (("maida",), "Refined Flour (Maida)", "kg"),
    (("basmati", "rice"), "Basmati Rice", "kg"),
    (("sugar", "cheeni"), "Sugar", "kg"),
    (("coffee", "beans"), "Roasted Coffee Beans", "kg"),
    (("lpg", "cylinder", "gas"), "Commercial LPG Cylinder", "pcs"),
    (("paper", "cup"), "Paper Cups", "pcs"),
    (("box", "container", "takeaway"), "Takeaway Containers", "pcs"),
]

# Matches patterns like "500g x 20", "500 gm * 20", "20x500g"
PACK_MULTI_RE = re.compile(
    r"(?:(\d+(?:\.\d+)?)\s*(kg|kgs|g|gm|gms|l|ltr|ml)\s*[x*]\s*(\d+(?:\.\d+)?))"
    r"|(?:(\d+(?:\.\d+)?)\s*[x*]\s*(\d+(?:\.\d+)?)\s*(kg|kgs|g|gm|gms|l|ltr|ml))",
    re.IGNORECASE,
)
# Matches single pack size in description like "15L Tin", "50kg Bori", "500g"
SINGLE_PACK_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|kgs|g|gm|gms|l|ltr|ml)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class NormalizationResult:
    canonical_name: str
    base_unit: BaseUnit
    normalized_base_qty: float
    normalized_unit_price: float


def _to_base(qty: float, unit: str) -> tuple[BaseUnit, float] | None:
    entry = UNIT_CONVERSIONS.get(unit.strip().lower())
    if not entry:
        return None
    base_unit, factor = entry
    return base_unit, qty * factor


def resolve_canonical_sku(raw_description: str) -> tuple[str, BaseUnit]:
    """Map a noisy vendor line item to a canonical ingredient name and base unit."""
    lowered = raw_description.lower()
    for keywords, canonical_name, default_unit in CANONICAL_ALIASES:
        # Match if any multi-word group or primary keyword hits cleanly
        if len(keywords) >= 2 and all(k in lowered for k in keywords[:2]):
            return canonical_name, default_unit
        if any(k in lowered for k in keywords) and (
            len(keywords) == 1 or keywords[0] in lowered
        ):
            return canonical_name, default_unit

    # Fallback: strip pack/unit noise to produce a clean title-cased SKU name
    cleaned = PACK_MULTI_RE.sub("", raw_description)
    cleaned = SINGLE_PACK_RE.sub("", cleaned)
    cleaned = re.sub(
        r"\b(peti|bori|tin|crate|box|bag|pack|pkt|jar|can)\b", "", cleaned, flags=re.IGNORECASE
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -–,")
    return (cleaned.title() or raw_description.strip().title()), "pcs"


def normalize_line_item(
    raw_description: str,
    raw_qty: float,
    raw_unit: str,
    unit_price: float,
    line_total: float,
) -> NormalizationResult:
    """Normalize local units (peti, bori, tin) and pack sizes into base units."""
    canonical_name, fallback_unit = resolve_canonical_sku(raw_description)
    unit_clean = raw_unit.strip().lower()

    # 1. Check explicit multi-pack in description (e.g., "Amul Btr 500g x 20")
    multi_match = PACK_MULTI_RE.search(raw_description)
    if multi_match:
        if multi_match.group(1):
            size = float(multi_match.group(1))
            u = multi_match.group(2)
            count = float(multi_match.group(3))
        else:
            count = float(multi_match.group(4))
            size = float(multi_match.group(5))
            u = multi_match.group(6)
        converted = _to_base(size * count, u)
        if converted:
            base_unit, per_billed_unit = converted
            total_base_qty = round(raw_qty * per_billed_unit, 4)
            effective_total = line_total if line_total > 0 else raw_qty * unit_price
            base_price = round(effective_total / total_base_qty, 2) if total_base_qty > 0 else 0.0
            return NormalizationResult(canonical_name, base_unit, total_base_qty, base_price)

    # 2. If billed unit is directly convertible (kg, g, L, ml, dozen, pcs)
    direct = _to_base(raw_qty, unit_clean)
    if direct and unit_clean not in {"pcs", "pc", "piece", "pieces", "nos", "unit", "units"}:
        base_unit, total_base_qty = direct
        total_base_qty = round(total_base_qty, 4)
        effective_total = line_total if line_total > 0 else raw_qty * unit_price
        base_price = round(effective_total / total_base_qty, 2) if total_base_qty > 0 else 0.0
        return NormalizationResult(canonical_name, base_unit, total_base_qty, base_price)

    # 3. Bulk local unit (peti, bori, tin, crate, bag) or pcs with embedded pack size (e.g. "15L Tin", "50kg Bori")
    single_match = SINGLE_PACK_RE.search(raw_description)
    if single_match:
        size = float(single_match.group(1))
        u = single_match.group(2)
        converted = _to_base(size, u)
        if converted:
            base_unit, per_pack_base = converted
            total_base_qty = round(raw_qty * per_pack_base, 4)
            effective_total = line_total if line_total > 0 else raw_qty * unit_price
            base_price = round(effective_total / total_base_qty, 2) if total_base_qty > 0 else 0.0
            return NormalizationResult(canonical_name, base_unit, total_base_qty, base_price)

    # 4. Fallback to pcs
    total_base_qty = round(raw_qty, 4)
    effective_total = line_total if line_total > 0 else raw_qty * unit_price
    base_price = round(effective_total / total_base_qty, 2) if total_base_qty > 0 else 0.0
    return NormalizationResult(canonical_name, fallback_unit, total_base_qty, base_price)
