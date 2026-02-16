from typing import Optional

from fastapi import APIRouter, Body, HTTPException, Query
from pydantic import BaseModel, Field

from ...app.state import ensure_artifacts_loaded
from ...tasks.task2_logic import (
    DEFAULT_WEIGHTS,
    MIN_SIMILARITY_THRESHOLD,
    find_similar_recipes,
    normalize_input_ingredients_with_qty,
)

router = APIRouter(tags=["Recipe Duplicates"])

class IngredientInput(BaseModel):
    name: str = Field(..., description="Ingredient name")
    quantity: Optional[str] = Field(None, description="Optional quantity")

class RecipeInput(BaseModel):
    name: str = Field(..., description="Recipe name")
    ingredients: list[IngredientInput] = Field(..., description="List of ingredients")

class DuplicateRequest(BaseModel):
    recipe: RecipeInput = Field(..., description="Recipe to find duplicates for")

@router.post("/api/recipe-duplicates")
def detect_duplicates(
    request: DuplicateRequest = Body(...),
    limit: int = Query(5, ge=1, le=20),
    ingredient_weight: float = Query(0.70, ge=0, le=1),
    name_weight: float = Query(0.30, ge=0, le=1),
    min_similarity: float = Query(MIN_SIMILARITY_THRESHOLD, ge=0, le=1),
):
    total_weight = ingredient_weight + name_weight
    if not (0.99 <= total_weight <= 1.01):
        raise HTTPException(status_code=400, detail=f"Weights must sum to 1.0 (got {total_weight})")

    weights = {
        "ingredient_similarity": ingredient_weight / total_weight,
        "name_similarity": name_weight / total_weight,
    }

    art = ensure_artifacts_loaded()

    query_name = request.recipe.name
    query_ingredients_raw = [i.model_dump() for i in request.recipe.ingredients]

    if not query_ingredients_raw:
        raise HTTPException(status_code=400, detail="Recipe must have at least one ingredient")

    query_ingredients_set, query_qty_map = normalize_input_ingredients_with_qty(
        query_ingredients_raw, art.authority_index
    )
    query_ingredients = frozenset(query_ingredients_set)

    normalization_stats = {
        "raw_count": len(query_ingredients_raw),
        "normalized_count": len(query_ingredients),
        "dropped_count": len(query_ingredients_raw) - len(query_ingredients),
    }

    if not query_ingredients:
        return {
            "query_recipe": query_name,
            "duplicates": [],
            "normalization_stats": normalization_stats,
            "message": "No ingredients could be normalized.",
        }

    warning = None
    if len(query_ingredients) <= 3:
        warning = (
            f"Query has only {len(query_ingredients)} ingredient(s). Using Overlap Coefficient "
            "(focuses on whether query ingredients are present in candidates). For better duplicate detection, "
            "provide more complete ingredient lists."
        )

    similar_recipes, search_stats = find_similar_recipes(
        query_name=query_name,
        query_ingredients=query_ingredients,
        query_qty_map=query_qty_map,
        recipe_index=art.recipe_index,
        inverted_index=art.inverted_index,
        top_k=limit,
        weights=weights,
        min_threshold=min_similarity,
        use_optimization=True,
    )

    return {
        "duplicates": [
            {"name": r["name"], "similarity": round(r["similarity"], 2)}
            for r in similar_recipes
        ]
    }

@router.post("/api/recipe-duplicates/detailed")
def detect_duplicates_detailed(
    request: DuplicateRequest = Body(...),
    limit: int = Query(5, ge=1, le=20),
    ingredient_weight: float = Query(0.70, ge=0, le=1),
    name_weight: float = Query(0.30, ge=0, le=1),
    min_similarity: float = Query(MIN_SIMILARITY_THRESHOLD, ge=0, le=1),
):
    total_weight = ingredient_weight + name_weight
    if not (0.99 <= total_weight <= 1.01):
        raise HTTPException(status_code=400, detail="Weights must sum to 1.0")

    weights = {
        "ingredient_similarity": ingredient_weight / total_weight,
        "name_similarity": name_weight / total_weight,
    }

    art = ensure_artifacts_loaded()

    query_name = request.recipe.name
    query_ingredients_raw = [i.model_dump() for i in request.recipe.ingredients]
    if not query_ingredients_raw:
        raise HTTPException(status_code=400, detail="Recipe must have at least one ingredient")

    query_ingredients_set, query_qty_map = normalize_input_ingredients_with_qty(
        query_ingredients_raw, art.authority_index
    )
    query_ingredients = frozenset(query_ingredients_set)

    normalization_stats = {
        "raw_count": len(query_ingredients_raw),
        "normalized_count": len(query_ingredients),
        "dropped_count": len(query_ingredients_raw) - len(query_ingredients),
    }

    if not query_ingredients:
        return {"query_recipe": query_name, "duplicates": [], "message": "No ingredients normalized"}

    similar_recipes, search_stats = find_similar_recipes(
        query_name=query_name,
        query_ingredients=query_ingredients,
        query_qty_map=query_qty_map,
        recipe_index=art.recipe_index,
        inverted_index=art.inverted_index,
        top_k=limit,
        weights=weights,
        min_threshold=min_similarity,
        use_optimization=True,
    )

    return {
        "query_recipe": query_name,
        "query_ingredients_normalized": sorted(list(query_ingredients)),
        "query_ingredient_count": len(query_ingredients),
        "normalization_stats": normalization_stats,
        "weights_used": weights,
        "search_stats": search_stats,
        "duplicates": [
            {
                "name": r["name"],
                "similarity": round(r["similarity"], 2),
                "breakdown": {
                    "ingredient_similarity": round(r["ingredient_similarity"], 3),
                    "name_similarity": round(r["name_similarity"], 3),
                    "matching_ingredients": r["matching_ingredients"],
                    "query_ingredient_count": len(query_ingredients),
                    "candidate_ingredient_count": r["total_ingredients"],
                    "ingredient_method": r.get("ingredient_method"),
                },
            }
            for r in similar_recipes
        ],
    }

@router.get("/api/recipe-duplicates/config")
def get_duplicate_config():
    art = ensure_artifacts_loaded()
    return {
        "version": "4.0 (Refactored - same logic)",
        "total_recipes_indexed": len(art.recipe_index),
        "default_weights": DEFAULT_WEIGHTS,
        "min_similarity_threshold": MIN_SIMILARITY_THRESHOLD,
        "similarity_methods": {
            "ingredient_similarity": "Adaptive (Overlap Coefficient for ≤3 ingredients, Jaccard for >3) + qty boost",
            "name_similarity": "Fuzzy string matching (SequenceMatcher)",
            "combined_score": "Weighted average of ingredient and name similarities",
        },
    }
