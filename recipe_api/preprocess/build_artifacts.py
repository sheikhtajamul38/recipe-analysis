from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import pickle

from ..core.normalization import build_authority_index, normalize_to_canonical
from ..core.quantity import parse_quantity

@dataclass(frozen=True)
class Artifacts:
    authority_list: List[Dict[str, Any]]
    authority_index: Dict[str, List[Dict[str, str]]]
    all_recipes: List[Dict[str, Any]]
    recipe_sets: List[Set[str]]
    inverted_index: Dict[str, List[int]]
    recipe_id_map: Dict[int, int]
    stats: Dict[str, Any]
    auto_stoplist: Set[str]
    total_recipes: int
    recipe_index: List[Dict[str, Any]]  # For Task 2: includes qty_map + recipe_sets_id

def build_recipe_sets_and_inverted_index(
    recipes: List[Dict[str, Any]],
    authority_index: Dict[str, List[Dict[str, str]]],
) -> Tuple[List[Set[str]], Dict[str, List[int]], Dict[int, int], Dict[str, Any]]:
    """Build recipe_sets (canonical ingredient sets) + inverted index."""
    recipe_sets: List[Set[str]] = []
    inv: Dict[str, List[int]] = defaultdict(list)
    recipe_id_map: Dict[int, int] = {}

    stats: Dict[str, Any] = {
        "total_recipes": len(recipes),
        "recipes_with_ingredients": 0,
        "recipes_skipped": 0,
        "normalization_success": 0,
        "normalization_failure": 0,
    }

    for original_idx, r in enumerate(recipes):
        raw_ings = r.get("ingredients", []) or []
        canon_set: Set[str] = set()

        for i in raw_ings:
            s = i if isinstance(i, str) else (i.get("name", "") if isinstance(i, dict) else "")
            if not s:
                continue

            canon = normalize_to_canonical(s, authority_index)
            if canon:
                canon_set.add(canon)
                stats["normalization_success"] += 1
            else:
                stats["normalization_failure"] += 1

        if not canon_set:
            stats["recipes_skipped"] += 1
            continue

        stats["recipes_with_ingredients"] += 1
        rid = len(recipe_sets)
        recipe_sets.append(canon_set)
        recipe_id_map[original_idx] = rid

        for ing in canon_set:
            inv[ing].append(rid)

    return recipe_sets, inv, recipe_id_map, stats

def build_auto_stoplist(inverted_index: Dict[str, List[int]], total_recipes: int, threshold: float = 0.25) -> Set[str]:
    manual_stoplist = {"water", "salt", "black pepper", "pepper"}
    stoplist = set(manual_stoplist)
    for ing, recipe_ids in inverted_index.items():
        if total_recipes > 0 and (len(recipe_ids) / total_recipes) > threshold:
            stoplist.add(ing)
    return stoplist

def build_recipe_index_with_qty(
    recipes: List[Dict[str, Any]],
    recipe_sets: List[Set[str]],
    recipe_id_map: Dict[int, int],
    authority_index: Dict[str, List[Dict[str, str]]],
) -> List[Dict[str, Any]]:
    """Build recipe index with canonical_ingredients + qty_map + recipe_sets_id."""
    recipe_index: List[Dict[str, Any]] = []

    for idx, recipe in enumerate(recipes):
        name = recipe.get("name", "") or recipe.get("title", "")
        if not name:
            continue

        if idx in recipe_id_map:
            recipe_sets_id = recipe_id_map[idx]
            canonical_ings = recipe_sets[recipe_sets_id]
        else:
            canonical_ings = set()

        if not canonical_ings:
            continue

        qty_map: Dict[str, Tuple[float, float, str]] = {}
        raw_ings = recipe.get("ingredients")
        if isinstance(raw_ings, list):
            for item in raw_ings:
                try:
                    if isinstance(item, dict):
                        q_str = item.get("quantity") or item.get("amount") or ""
                        n_str = item.get("name") or item.get("ingredient") or ""
                        raw = f"{q_str} {n_str}".strip()
                        parsed_qty = parse_quantity(q_str) if q_str else None
                    else:
                        raw = str(item)
                        parsed_qty = None

                    canonical = normalize_to_canonical(raw, authority_index)
                    if canonical and parsed_qty and canonical not in qty_map:
                        qty_map[canonical] = parsed_qty
                except Exception:
                    continue

        recipe_index.append({
            "id": idx,
            "name": name,
            "canonical_ingredients": canonical_ings,
            "qty_map": qty_map,
            "recipe_sets_id": recipe_sets_id,
        })

    return recipe_index

def save_artifacts(artifacts: Artifacts, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "artifacts.pkl", "wb") as f:
        pickle.dump(artifacts, f, protocol=pickle.HIGHEST_PROTOCOL)

def load_artifacts(out_dir: Path) -> Artifacts:
    with open(out_dir / "artifacts.pkl", "rb") as f:
        return pickle.load(f)
