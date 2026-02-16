from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional, Set

from ..core.normalization import (
    RankingMode,
    calculate_lift,
    calculate_npmi,
    normalize_to_canonical,
)

# Case-mode: staple exclusions and sugar collapsing (kept identical to app3)
CASE_STAPLE_EXCLUDE = {
    "salt", "black pepper", "pepper", "water",
    "eggs", "flour", "butter", "unsalted butter", "salted butter",
    "milk", "whole milk", "skim milk", "low fat milk",
    "oil", "neutral oil", "olive oil",
    "baking powder", "baking soda",
}

CASE_BUCKET_MAP = {
    "white sugar": "sugar",
    "brown sugar": "sugar",
    "powdered sugar": "sugar",
    "raw sugar": "sugar",
    "sugar": "sugar",
}

def apply_case_mode_transform(ing: str) -> Optional[str]:
    if not ing:
        return None
    x = CASE_BUCKET_MAP.get(ing, ing)
    if x in CASE_STAPLE_EXCLUDE:
        return None
    return x

def ingredient_cooccurrence_strict(
    ingredient: str,
    limit: int,
    case_mode: bool,
    *,
    authority_index,
    recipe_sets,
    inverted_index,
) -> Dict[str, Any]:
    """
    STRICT Task-1 endpoint.

    Returns EXACT schema:
    {
      "ingredient": "<canonical ingredient>",
      "cooccurrence": [{"ingredient": "<other>", "count": N}, ...]
    }
    """
    qcanon = normalize_to_canonical(ingredient, authority_index)
    if not qcanon:
        # caller should map to HTTP 404
        raise KeyError(f"Ingredient '{ingredient}' could not be normalized.")

    recipe_ids_a = inverted_index.get(qcanon, [])
    if not recipe_ids_a:
        return {"ingredient": qcanon, "cooccurrence": []}

    raw_counts = Counter()

    for rid in recipe_ids_a:

        if not case_mode:
            # ORIGINAL BEHAVIOR (unchanged)
            for item in recipe_sets[rid]:
                if item == qcanon:
                    continue
                raw_counts[item] += 1

        else:
            # FIXED CASE MODE: count each transformed ingredient
            # at most once per recipe (prevents sugar double-counting)
            seen_in_recipe = set()

            for item in recipe_sets[rid]:
                if item == qcanon:
                    continue

                item2 = apply_case_mode_transform(item)
                if not item2:
                    continue

                seen_in_recipe.add(item2)

            raw_counts.update(seen_in_recipe)

    top = raw_counts.most_common(limit)

    return {
        "ingredient": qcanon,
        "cooccurrence": [
            {"ingredient": ing, "count": int(cnt)}
            for ing, cnt in top
        ],
    }


def ingredient_cooccurrence_advanced(
    ingredient: str,
    limit: int,
    ranking: RankingMode,
    *,
    authority_index,
    recipe_sets,
    inverted_index,
    total_recipes: int,
    auto_stoplist: Set[str],
    min_cooccurrence_count: int = 30,
) -> Dict[str, Any]:
    qcanon = normalize_to_canonical(ingredient, authority_index)
    if not qcanon:
        raise KeyError(f"Ingredient '{ingredient}' could not be normalized.")

    recipe_ids_a = inverted_index.get(qcanon, [])
    count_a = len(recipe_ids_a)
    if not recipe_ids_a:
        return {
            "ingredient": qcanon,
            "original_query": ingredient,
            "ranking_mode": ranking,
            "cooccurrence": [],
            "recipes_count": 0,
            "total_recipes": total_recipes,
        }

    raw_counts = Counter()
    for rid in recipe_ids_a:
        for item in recipe_sets[rid]:
            if item != qcanon:
                raw_counts[item] += 1

    if ranking == RankingMode.COUNT:
        scored_items = [(ing, cnt, float(cnt)) for ing, cnt in raw_counts.items()]
    elif ranking == RankingMode.STOPLIST:
        scored_items = [(ing, cnt, float(cnt)) for ing, cnt in raw_counts.items() if ing not in auto_stoplist]
    elif ranking == RankingMode.PMI:
        scored_items = []
        for ing, count_ab in raw_counts.items():
            if count_ab < min_cooccurrence_count:
                continue
            count_b = len(inverted_index.get(ing, []))
            npmi = calculate_npmi(count_ab, count_a, count_b, total_recipes)
            if npmi > 0:
                scored_items.append((ing, count_ab, npmi))
    elif ranking == RankingMode.LIFT:
        scored_items = []
        for ing, count_ab in raw_counts.items():
            if count_ab < min_cooccurrence_count:
                continue
            count_b = len(inverted_index.get(ing, []))
            lift = calculate_lift(count_ab, count_a, count_b, total_recipes)
            if lift > 1.0:
                scored_items.append((ing, count_ab, lift))
    else:
        scored_items = [(ing, cnt, float(cnt)) for ing, cnt in raw_counts.items()]

    top_items = sorted(scored_items, key=lambda x: (-x[2], x[0]))[:limit]

    result: Dict[str, Any] = {
        "ingredient": qcanon,
        "original_query": ingredient,
        "ranking_mode": ranking,
        "recipes_count": count_a,
        "total_recipes": total_recipes,
        "cooccurrence": [],
    }

    if ranking in (RankingMode.COUNT, RankingMode.STOPLIST):
        result["cooccurrence"] = [
            {"ingredient": ing, "count": int(count_ab), "percentage": round(100 * count_ab / count_a, 1)}
            for ing, count_ab, _score in top_items
        ]
    elif ranking == RankingMode.PMI:
        result["cooccurrence"] = [
            {"ingredient": ing, "npmi": round(score, 3), "count": int(count_ab)}
            for ing, count_ab, score in top_items
        ]
        result["config"] = {"metric": "NPMI", "minimum_count": min_cooccurrence_count}
    elif ranking == RankingMode.LIFT:
        result["cooccurrence"] = [
            {"ingredient": ing, "lift": round(score, 2), "count": int(count_ab)}
            for ing, count_ab, score in top_items
        ]
        result["config"] = {"metric": "Lift", "minimum_count": min_cooccurrence_count}

    return result
