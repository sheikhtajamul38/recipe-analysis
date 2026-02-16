
# Quantity Parsing (v4.0)

import re
from typing import Optional, Tuple

FRACTION_RE = r"(?:(\d+)\s+)?(\d+)\s*/\s*(\d+)"  # "1 1/2" or "1/2"
NUM_RE = r"(\d+(?:\.\d+)?)"  # "2.5" or "3"

UNIT_ALIASES = {
    # Volume
    "cup": "cup", "cups": "cup", "c": "cup",
    "tbsp": "tbsp", "tablespoon": "tbsp", "tablespoons": "tbsp",
    "tsp": "tsp", "teaspoon": "tsp", "teaspoons": "tsp",
    "ml": "ml", "l": "l",

    # Weight
    "g": "g", "kg": "kg",
    "oz": "oz", "lb": "lb", "pound": "lb", "pounds": "lb",

    # Count
    "clove": "clove", "cloves": "clove",
    "can": "can", "package": "pkg", "piece": "piece",
}

UNIT_FAMILY = {
    "cup": "vol", "tbsp": "vol", "tsp": "vol", "ml": "vol", "l": "vol",
    "g": "wt", "kg": "wt", "oz": "wt", "lb": "wt",
    "clove": "count", "can": "count", "pkg": "count", "piece": "count",
}

def _frac_to_float(m) -> float:
    """Convert fraction match to float."""
    whole = float(m.group(1)) if m.group(1) else 0.0
    num, den = float(m.group(2)), float(m.group(3))
    return whole + (num / den)

def parse_quantity(q: Optional[str]) -> Optional[Tuple[float, float, str]]:
    """
    Parse quantity into (low, high, unit).

    Examples:
    - "3 cups" -> (3.0, 3.0, "cup")
    - "1 1/2 tsp" -> (1.5, 1.5, "tsp")
    - "2-3 tbsp" -> (2.0, 3.0, "tbsp")
    """
    if not q:
        return None

    s = q.strip().lower()
    s = s.replace("–", "-").replace("—", "-")

    # Find unit
    unit = None
    for tok in re.findall(r"[a-z]+", s):
        if tok in UNIT_ALIASES:
            unit = UNIT_ALIASES[tok]
            break
    if not unit:
        return None

    # Range (2-3, 2 to 3)
    m = re.search(rf"{NUM_RE}\s*(?:-|to)\s*{NUM_RE}", s)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        return (min(lo, hi), max(lo, hi), unit)

    # Fraction
    mf = re.search(FRACTION_RE, s)
    if mf:
        v = _frac_to_float(mf)
        return (v, v, unit)

    # Number
    mn = re.search(NUM_RE, s)
    if mn:
        v = float(mn.group(1))
        return (v, v, unit)

    return None

def quantity_similarity(q1, q2) -> float:
    """
    Compare quantities, returns 0.0-1.0.
    Only compares if unit families match.
    """
    if not q1 or not q2:
        return 0.0

    lo1, hi1, u1 = q1
    lo2, hi2, u2 = q2

    if UNIT_FAMILY.get(u1) != UNIT_FAMILY.get(u2):
        return 0.0

    m1 = (lo1 + hi1) / 2.0
    m2 = (lo2 + hi2) / 2.0

    if m1 <= 0 or m2 <= 0:
        return 0.0

    rel_diff = abs(m1 - m2) / max(m1, m2)
    return max(0.0, 1.0 - rel_diff)
