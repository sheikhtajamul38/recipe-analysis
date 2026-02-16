import math
import re
from collections import defaultdict
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .text import clean_text_keep_words, tokenize

# Constants (Task 1 normalization pipeline)

MEASUREMENTS = {
    "cup", "cups", "teaspoon", "teaspoons", "tablespoon", "tablespoons", "tbsp", "tsp",
    "pound", "pounds", "lb", "lbs", "ounce", "ounces", "oz",
    "package", "packages", "pkg", "can", "cans", "jar", "jars", "bottle", "bottles",
    "bag", "bags", "container", "containers", "carton", "cartons",
    "clove", "cloves", "slice", "slices", "dash", "dashes", "pinch", "pinches",
    "sprig", "sprigs", "stalk", "stalks",
    "quart", "quarts", "pint", "pints", "gallon", "gallons",
    "liter", "liters", "milliliter", "milliliters", "ml", "l",
    "g", "kg", "mg", "gram", "grams", "kilogram", "kilograms",
    "fluid", "fl", "whole", "large", "small", "medium"
}

PREP_DESCRIPTORS = {
    "chopped", "finely", "roughly", "diced", "minced", "crushed", "grated", "shredded",
    "sliced", "peeled", "seeded", "cored", "trimmed", "halved", "quartered",
    "softened", "melted", "room", "temperature", "beaten", "whisked",
    "drained", "rinsed", "packed", "divided", "separated",
    "fresh", "frozen", "cooked", "uncooked", "raw", "warm", "cold", "hot", "chilled",
    "optional", "to", "taste", "plus", "more", "for", "serving",
    "ground", "whole", "dried", "active", "instant", "dry",
    "such", "as", "or", "and", "the", "a", "an"
}

FRACTION_RE = r"(?:\d+\s*/\s*\d+)"
NUMBER_RE = r"(?:\d+(?:\.\d+)?)"
RANGE_RE = rf"(?:{NUMBER_RE}\s*-\s*{NUMBER_RE})"


# Quantity stripping

def strip_quantity_and_units(raw_line: str) -> str:
    """Remove leading quantities + measurement units."""
    if not raw_line:
        return ""

    s = raw_line.lower()
    s = s.replace(",", " ").replace(";", " ").replace(":", " ")
    s = re.sub(r"\([^)]*\)", " ", s)

    lead_qty = rf"^\s*(?:{RANGE_RE}|{FRACTION_RE}|{NUMBER_RE})(?:\s+(?:{FRACTION_RE}|{NUMBER_RE}))?\s+"
    s = re.sub(lead_qty, "", s)

    words = tokenize(clean_text_keep_words(s))
    if words:
        if words[0] in MEASUREMENTS:
            words = words[1:]
        if words and words[0] == "of":
            words = words[1:]

    return " ".join(words).strip()

# Authority list matching

def build_authority_index(authority_items: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, str]]]:
    """Build inverted index for authority list, token -> candidates sorted by longest match_key."""
    idx: Dict[str, List[Dict[str, str]]] = defaultdict(list)

    for it in authority_items:
        original = it.get("searchValue", "")
        if not original:
            continue
        mk = clean_text_keep_words(original)
        if not mk:
            continue

        for w in set(tokenize(mk)):
            idx[w].append({"match_key": mk, "original": original})

    for w in idx:
        idx[w].sort(key=lambda x: len(x["match_key"]), reverse=True)

    return idx

def match_to_authority(raw_line: str, authority_index: Dict[str, List[Dict[str, str]]]) -> Optional[str]:
    """Token-based substring match against authority list, returning the longest match."""
    line = clean_text_keep_words(raw_line)
    if not line:
        return None

    padded = f" {line} "
    candidates = []

    for w in set(tokenize(line)):
        for entry in authority_index.get(w, []):
            mk = entry["match_key"]
            if f" {mk} " in padded:
                candidates.append(entry)

    if not candidates:
        return None

    best = max(candidates, key=lambda x: len(x["match_key"]))
    return best["original"].lower()

def remove_descriptors(text: str) -> str:
    """Remove cooking descriptors/common words."""
    s = clean_text_keep_words(text)
    toks = [t for t in tokenize(s) if t not in PREP_DESCRIPTORS]
    return " ".join(toks).strip()

# Variant mapping (explicit only)

VARIANT_TO_PARENT = {
    # Oils
    "extra virgin olive oil": "olive oil",
    "virgin olive oil": "olive oil",
    "light olive oil": "olive oil",
    "evoo": "olive oil",

    "vegetable oil": "neutral oil",
    "canola oil": "neutral oil",
    "corn oil": "neutral oil",
    "sunflower oil": "neutral oil",
    "grapeseed oil": "neutral oil",
    "safflower oil": "neutral oil",

    "sesame oil": "sesame oil",
    "toasted sesame oil": "sesame oil",
    "coconut oil": "coconut oil",
    "peanut oil": "peanut oil",
    "avocado oil": "avocado oil",
    "walnut oil": "walnut oil",

    # Sugars
    "light brown sugar": "brown sugar",
    "dark brown sugar": "brown sugar",
    "packed brown sugar": "brown sugar",

    "granulated sugar": "white sugar",
    "white granulated sugar": "white sugar",
    "cane sugar": "white sugar",
    "superfine sugar": "white sugar",
    "caster sugar": "white sugar",
    "fine sugar": "white sugar",

    "confectioners sugar": "powdered sugar",
    "confectioners' sugar": "powdered sugar",
    "icing sugar": "powdered sugar",
    "10x sugar": "powdered sugar",

    "raw sugar": "raw sugar",
    "turbinado sugar": "raw sugar",
    "demerara sugar": "raw sugar",

    # Flour
    "all purpose flour": "all purpose flour",
    "all-purpose flour": "all purpose flour",
    "plain flour": "all purpose flour",
    "ap flour": "all purpose flour",

    "bread flour": "bread flour",
    "cake flour": "cake flour",
    "pastry flour": "pastry flour",
    "self rising flour": "self rising flour",
    "self-rising flour": "self rising flour",
    "whole wheat flour": "whole wheat flour",
    "wheat flour": "whole wheat flour",

    # Salt
    "kosher salt": "salt",
    "sea salt": "salt",
    "table salt": "salt",
    "fine salt": "salt",
    "coarse salt": "salt",
    "iodized salt": "salt",
    "himalayan salt": "salt",
    "celtic salt": "salt",

    # Butter
    "unsalted butter": "unsalted butter",
    "sweet butter": "unsalted butter",
    "sweet cream butter": "unsalted butter",
    "salted butter": "salted butter",

    # Milk
    "whole milk": "whole milk",
    "full fat milk": "whole milk",
    "skim milk": "skim milk",
    "nonfat milk": "skim milk",
    "fat free milk": "skim milk",
    "2% milk": "low fat milk",
    "1% milk": "low fat milk",
    "low fat milk": "low fat milk",

    # Eggs
    "large eggs": "eggs",
    "egg": "eggs",
    "whole eggs": "eggs",
    "egg whites": "egg whites",
    "egg white": "egg whites",
    "egg yolks": "egg yolks",
    "egg yolk": "egg yolks",

    # Vanilla
    "pure vanilla extract": "vanilla extract",
    "vanilla extract": "vanilla extract",
    "vanilla essence": "vanilla extract",

    # Baking agents
    "baking powder": "baking powder",
    "double acting baking powder": "baking powder",
    "baking soda": "baking soda",
    "bicarbonate of soda": "baking soda",

    # Pepper
    "ground black pepper": "black pepper",
    "cracked black pepper": "black pepper",
    "whole black peppercorns": "black pepper",

    # Onion
    "yellow onion": "onion",
    "yellow onions": "onion",
    "white onion": "onion",
    "white onions": "onion",
    "sweet onion": "onion",
    "spanish onion": "onion",
    "red onion": "red onion",
    "red onions": "red onion",
    "green onions": "green onions",
    "scallions": "green onions",
    "spring onions": "green onions",

    # Garlic
    "garlic clove": "garlic",
    "garlic cloves": "garlic",
    "fresh garlic": "garlic",
    "garlic powder": "garlic powder",

    # Tomatoes
    "plum tomatoes": "tomatoes",
    "roma tomatoes": "tomatoes",
    "fresh tomatoes": "tomatoes",
    "canned tomatoes": "canned tomatoes",
    "diced tomatoes": "canned tomatoes",
    "crushed tomatoes": "canned tomatoes",
}

def apply_variant_mapping(name: str) -> str:
    """Explicit semantic mapping only. If not in map, return cleaned name as-is."""
    if not name:
        return ""
    n = clean_text_keep_words(name)
    return VARIANT_TO_PARENT.get(n, n)

def normalize_to_canonical(raw_line: str, authority_index: Dict[str, List[Dict[str, str]]]) -> Optional[str]:
    """
    Normalization pipeline:
    1) Strip quantity/units
    2) Match to authority list (searchValue)
    3) Remove descriptors
    4) Apply explicit variant mapping

    If authority match fails, it will fall back to cleaned stripped string.
    """
    stripped = strip_quantity_and_units(raw_line)
    candidate = stripped or raw_line

    authority_match = match_to_authority(candidate, authority_index)
    if not authority_match:
        authority_match = match_to_authority(raw_line, authority_index)

    if authority_match:
        core = remove_descriptors(authority_match)
        if not core:
            return None
        canonical = apply_variant_mapping(core)
        return canonical if canonical else None

    fallback = remove_descriptors(clean_text_keep_words(candidate))
    fallback = apply_variant_mapping(fallback)
    return fallback if fallback else None


# Advanced ranking helpers (Task 1)

class RankingMode(str, Enum):
    COUNT = "count"
    PMI = "pmi"
    LIFT = "lift"
    STOPLIST = "stoplist"

def calculate_npmi(count_ab: int, count_a: int, count_b: int, total_recipes: int) -> float:
    if count_ab == 0 or count_a == 0 or count_b == 0:
        return float("-inf")
    p_ab = count_ab / total_recipes
    p_a = count_a / total_recipes
    p_b = count_b / total_recipes
    if p_ab == 0 or p_a == 0 or p_b == 0:
        return float("-inf")
    pmi = math.log2(p_ab / (p_a * p_b))
    return pmi / (-math.log2(p_ab))

def calculate_lift(count_ab: int, count_a: int, count_b: int, total_recipes: int) -> float:
    if count_ab == 0 or count_a == 0 or count_b == 0:
        return 0.0
    p_ab = count_ab / total_recipes
    p_a = count_a / total_recipes
    p_b = count_b / total_recipes
    if p_a == 0 or p_b == 0:
        return 0.0
    return p_ab / (p_a * p_b)
