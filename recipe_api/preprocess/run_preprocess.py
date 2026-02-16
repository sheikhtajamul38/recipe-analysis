from __future__ import annotations

import os
from pathlib import Path

from ..core.normalization import build_authority_index
from .loader import load_allrecipes, load_json_maybe_gzip
from .build_artifacts import (
    Artifacts,
    build_auto_stoplist,
    build_recipe_index_with_qty,
    build_recipe_sets_and_inverted_index,
    save_artifacts,
)

def run_preprocess(
    data_dir: Path,
    out_dir: Path,
    allrecipes_filename: str = "allrecipes.com_database_12042020000000.json.gz",
    ingredient_list_filename: str = "ingredient-list.json",
) -> Path:
    """
    Build all precomputed artifacts (Task 1 + Task 2) and save to out_dir.
    """
    allrecipes_path = data_dir / allrecipes_filename
    if not allrecipes_path.exists():
        # fallback
        allrecipes_path = data_dir / allrecipes_filename.replace(".gz", "")
    ingredient_list_path = data_dir / ingredient_list_filename

    if not data_dir.exists():
        raise RuntimeError(f"DATA_DIR not found: {data_dir}")
    if not ingredient_list_path.exists():
        raise RuntimeError(f"ingredient-list.json not found at: {ingredient_list_path}")
    if not allrecipes_path.exists():
        raise RuntimeError(f"Allrecipes dataset not found at: {allrecipes_path}")

    authority_list = load_json_maybe_gzip(ingredient_list_path)
    authority_index = build_authority_index(authority_list)

    all_recipes = load_allrecipes(allrecipes_path)

    recipe_sets, inverted_index, recipe_id_map, stats = build_recipe_sets_and_inverted_index(
        all_recipes, authority_index
    )
    total_recipes = len(recipe_sets)

    auto_stoplist = build_auto_stoplist(inverted_index, total_recipes, threshold=0.25)

    recipe_index = build_recipe_index_with_qty(
        recipes=all_recipes,
        recipe_sets=recipe_sets,
        recipe_id_map=recipe_id_map,
        authority_index=authority_index,
    )

    artifacts = Artifacts(
        authority_list=authority_list,
        authority_index=authority_index,
        all_recipes=all_recipes,
        recipe_sets=recipe_sets,
        inverted_index=inverted_index,
        recipe_id_map=recipe_id_map,
        stats=stats,
        auto_stoplist=auto_stoplist,
        total_recipes=total_recipes,
        recipe_index=recipe_index,
    )

    save_artifacts(artifacts, out_dir)
    return out_dir / "artifacts.pkl"

if __name__ == "__main__":
    # Resolve project root (preprocess/run_preprocess.py → preprocess → recipe_api → project root)
    project_root = Path(__file__).resolve().parents[2]

    default_data_dir = Path(
        os.environ.get("RECIPE_DATA_DIR", str(project_root / "data"))
    ).expanduser().resolve()

    default_out_dir = Path(
        os.environ.get("RECIPE_PROCESSED_DIR", str(project_root / "data" / "processed"))
    ).expanduser().resolve()

    default_out_dir.mkdir(parents=True, exist_ok=True)

    out_file = run_preprocess(default_data_dir, default_out_dir)
    print(f" Preprocess complete. Wrote: {out_file}")

