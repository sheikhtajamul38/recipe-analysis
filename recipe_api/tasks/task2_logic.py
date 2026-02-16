from __future__ import annotations

from collections import defaultdict
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Set, Tuple

from ..core.quantity import parse_quantity, quantity_similarity
from ..core.text import clean_text_keep_words
from ..core.normalization import normalize_to_canonical

DEFAULT_WEIGHTS = {"ingredient_similarity": 0.70, "name_similarity": 0.30}
MIN_SIMILARITY_THRESHOLD = 0.30
OVERLAP_COEFFICIENT_THRESHOLD = 3

def jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0

def overlap_coefficient(set_a: Set[str], set_b: Set[str]) -> float:
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    return intersection / min(len(set_a), len(set_b))

def adaptive_ingredient_similarity_with_qty(
    query_set: Set[str],
    candidate_set: Set[str],
    query_qty_map: Dict[str, Tuple[float, float, str]],
    candidate_qty_map: Dict[str, Tuple[float, float, str]],
) -> Tuple[float, str]:
    query_size = len(query_set)

    if query_size <= OVERLAP_COEFFICIENT_THRESHOLD:
        base_sim = overlap_coefficient(query_set, candidate_set)
        method = "Overlap Coefficient"
    else:
        base_sim = jaccard_similarity(query_set, candidate_set)
        method = "Jaccard"

    intersection = query_set & candidate_set
    if not intersection:
        return base_sim, method

    qty_sims = []
    for ing in intersection:
        q_qty = query_qty_map.get(ing)
        c_qty = candidate_qty_map.get(ing)
        qty_sims.append(quantity_similarity(q_qty, c_qty))

    avg_qty_sim = sum(qty_sims) / len(qty_sims) if qty_sims else 0.0
    boosted_sim = min(1.0, base_sim * (1.0 + 0.10 * avg_qty_sim))
    return boosted_sim, f"{method}+qty"

def name_similarity_fuzzy(name_a: str, name_b: str) -> float:
    if not name_a or not name_b:
        return 0.0
    a = clean_text_keep_words(name_a)
    b = clean_text_keep_words(name_b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()

def calculate_combined_similarity(ingredient_sim: float, name_sim: float, weights: Dict[str, float]) -> float:
    return weights["ingredient_similarity"] * ingredient_sim + weights["name_similarity"] * name_sim

def normalize_input_ingredients_with_qty(
    ingredients: List[Dict[str, Any]],
    authority_index: Dict[str, List[Dict[str, str]]],
) -> Tuple[Set[str], Dict[str, Tuple[float, float, str]]]:
    canonical_set: Set[str] = set()
    qty_map: Dict[str, Tuple[float, float, str]] = {}

    for ing in ingredients:
        name = (ing or {}).get("name") if isinstance(ing, dict) else None
        qty = (ing or {}).get("quantity") if isinstance(ing, dict) else None
        if not name:
            continue

        parsed_qty = parse_quantity(qty) if qty else None
        raw = f"{qty} {name}" if qty else name
        canonical = normalize_to_canonical(raw, authority_index)

        if canonical:
            canonical_set.add(canonical)
            if parsed_qty and canonical not in qty_map:
                qty_map[canonical] = parsed_qty

    return canonical_set, qty_map

def get_candidate_recipes_fast(
    query_ingredients: Set[str],
    inverted_index: Dict[str, List[int]],
    recipe_index: List[Dict[str, Any]],
    min_shared: int,
) -> Tuple[List[Dict[str, Any]], int]:
    stoplist = {"salt", "pepper", "water", "black pepper"}
    query_filtered = set(query_ingredients) - stoplist

    # Fallback: don't let stoplist kill single-ingredient queries
    if not query_filtered:
        query_filtered = set(query_ingredients)

    recipe_overlap_count: Dict[int, int] = defaultdict(int)

    for ing in query_filtered:
        recipe_sets_ids = inverted_index.get(ing, [])
        for rsid in recipe_sets_ids:
            recipe_overlap_count[rsid] += 1

    candidate_recipe_sets_ids = {
        rsid for rsid, count in recipe_overlap_count.items()
        if count >= min_shared
    }

    candidates = [
        recipe for recipe in recipe_index
        if recipe.get("recipe_sets_id") in candidate_recipe_sets_ids
    ]

    return candidates, len(recipe_index)

def find_similar_recipes(
    query_name: str,
    query_ingredients: Set[str],
    query_qty_map: Dict[str, Tuple[float, float, str]],
    recipe_index: List[Dict[str, Any]],
    inverted_index: Dict[str, List[int]],
    *,
    top_k: int = 5,
    weights: Optional[Dict[str, float]] = None,
    min_threshold: float = MIN_SIMILARITY_THRESHOLD,
    use_optimization: bool = True,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    if weights is None:
        weights = DEFAULT_WEIGHTS

    assert isinstance(query_ingredients, (set, frozenset))
    initial_query_size = len(query_ingredients)

    stoplist = {"salt", "pepper", "water", "black pepper"}
    query_effective = query_ingredients - stoplist
    if not query_effective:
        query_effective = query_ingredients

    query_size_eff = len(query_effective)
    min_shared = 1 if query_size_eff <= 1 else 2

    if use_optimization and len(query_ingredients) > 0:
        candidates, total_pool = get_candidate_recipes_fast(
            query_ingredients, inverted_index, recipe_index, min_shared=min_shared
        )
        candidates_considered = len(candidates)
    else:
        candidates = recipe_index
        candidates_considered = len(recipe_index)
        total_pool = len(recipe_index)

    assert len(query_ingredients) == initial_query_size

    similarities: List[Dict[str, Any]] = []
    query_size = len(query_ingredients)
    min_candidate_size = max(2, int(query_size * 0.4))

    for candidate in candidates:
        candidate_size = len(candidate["canonical_ingredients"])

        if query_size > 3 and candidate_size < min_candidate_size:
            continue

        ing_sim, method = adaptive_ingredient_similarity_with_qty(
            query_ingredients,
            candidate["canonical_ingredients"],
            query_qty_map,
            candidate.get("qty_map", {}),
        )

        matching_count = len(query_ingredients & candidate["canonical_ingredients"])
        if matching_count > query_size:
            raise AssertionError(
                f"CRITICAL BUG: Matching count ({matching_count}) > query size ({query_size})!"
            )

        name_sim = name_similarity_fuzzy(query_name, candidate["name"])
        combined_sim = calculate_combined_similarity(ing_sim, name_sim, weights)

        if combined_sim >= min_threshold:
            similarities.append({
                "name": candidate["name"],
                "similarity": combined_sim,
                "ingredient_similarity": ing_sim,
                "ingredient_method": method,
                "name_similarity": name_sim,
                "matching_ingredients": matching_count,
                "total_ingredients": candidate_size,
            })

    similarities.sort(key=lambda x: -x["similarity"])

    stats = {
        "query_ingredient_count": len(query_ingredients),
        "query_effective_count": len(query_effective),
        "total_recipes": total_pool,
        "candidates_considered": candidates_considered,
        "min_shared_used": min_shared,
        "optimization_speedup": f"{total_pool / max(candidates_considered, 1):.1f}x",
        "results_above_threshold": len(similarities),
        "similarity_method": (
            f"{'Overlap Coefficient+qty' if len(query_ingredients) <= OVERLAP_COEFFICIENT_THRESHOLD else 'Jaccard+qty'} "
            f"(based on query size: {len(query_ingredients)} ingredients)"
        ),
    }

    return similarities[:top_k], stats
