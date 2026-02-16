from fastapi import APIRouter

from ...app.state import ensure_artifacts_loaded

router = APIRouter(tags=["Info"])

@router.get("/api/stats")
def stats():
    art = ensure_artifacts_loaded()
    return {
        "total_raw_recipes_loaded": len(art.all_recipes),
        "total_recipe_sets": art.total_recipes,
        "unique_canonical_ingredients": len(art.inverted_index),
        "processing_stats": art.stats,
    }

@router.get("/")
def root():
    return {
        "name": "Allrecipes Case Study API",
        "docs": "/docs",
        "endpoints": {
            "task1": {
                "strict": "/api/ingredient-cooccurrence?ingredient=cinnamon",
                "advanced": "/api/ingredient-cooccurrence/advanced?ingredient=cinnamon&ranking=pmi",
            },
            "task2": {
                "main": "POST /api/recipe-duplicates",
                "detailed": "POST /api/recipe-duplicates/detailed",
            },
        },
    }
