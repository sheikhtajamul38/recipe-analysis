from fastapi import FastAPI

from .api.routers import misc, task1, task2
from .app.state import ensure_artifacts_loaded

def create_app() -> FastAPI:
    app = FastAPI(
        title="Allrecipes Data Engineer Case Study API",
        description="Ingredient co-occurrence + Recipe duplicates with shared preprocessing.",
        version="1.0.0",
    )

    # Load artifacts at startup so Swagger calls are fast after boot
    @app.on_event("startup")
    def _startup():
        ensure_artifacts_loaded()

    app.include_router(misc.router)
    app.include_router(task1.router)
    app.include_router(task2.router)
    return app

app = create_app()
