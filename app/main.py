from __future__ import annotations

from fastapi import FastAPI

from app.api.translate import router as translate_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Ollama2API",
        version="0.1.0",
        description="Local API gateway for Ollama-backed translation.",
    )

    @app.get("/healthz", tags=["health"])
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(translate_router)
    return app


app = create_app()

