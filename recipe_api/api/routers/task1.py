from fastapi import APIRouter, HTTPException, Query

from ...app.state import ensure_artifacts_loaded
from ...core.normalization import RankingMode
from ...tasks.task1_logic import ingredient_cooccurrence_advanced, ingredient_cooccurrence_strict

router = APIRouter(tags=["Ingredient Co-occurrence"])

@router.get("/api/ingredient-cooccurrence")
def ingredient_cooccurrence(
    ingredient: str = Query(..., description="Ingredient to find co-occurrences for"),
    limit: int = Query(10, ge=1, le=50, description="Number of results to return"),
    case_mode: bool = Query(
        False,
        description="If true, excludes staple ingredients and collapses sugar variants into 'sugar'.",
    ),
):
    art = ensure_artifacts_loaded()
    try:
        return ingredient_cooccurrence_strict(
            ingredient=ingredient,
            limit=limit,
            case_mode=case_mode,
            authority_index=art.authority_index,
            recipe_sets=art.recipe_sets,
            inverted_index=art.inverted_index,
        )
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/api/ingredient-cooccurrence/advanced")
def ingredient_cooccurrence_advanced_route(
    ingredient: str = Query(..., description="Ingredient to find co-occurrences for"),
    limit: int = Query(10, ge=1, le=50, description="Number of results to return"),
    ranking: RankingMode = Query(RankingMode.COUNT, description="count | stoplist | pmi | lift"),
):
    art = ensure_artifacts_loaded()
    try:
        return ingredient_cooccurrence_advanced(
            ingredient=ingredient,
            limit=limit,
            ranking=ranking,
            authority_index=art.authority_index,
            recipe_sets=art.recipe_sets,
            inverted_index=art.inverted_index,
            total_recipes=art.total_recipes,
            auto_stoplist=art.auto_stoplist,
        )
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
