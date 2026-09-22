"""FastAPI application entrypoint."""
from fastapi import FastAPI

from app.api.routes import router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Competitor Intelligence API",
        version="0.1.0",
        description="Real-time competitor monitoring and analysis platform",
    )
    app.include_router(router)
    return app


app = create_app()
