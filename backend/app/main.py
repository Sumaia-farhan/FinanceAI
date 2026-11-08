from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.v1.router import router
from app.core.config import Settings
from app.core.errors import register_error_handlers


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = None
        app.state.sessions = None
        if config.database_url:
            engine = create_engine(config.database_url, pool_pre_ping=True)
            app.state.sessions = sessionmaker(engine, expire_on_commit=False)
        try:
            with httpx.Client(timeout=5.0) as client:
                app.state.auth_client = client
                yield
        finally:
            if engine is not None:
                engine.dispose()

    app = FastAPI(title="FinanceAI API", version="0.2.0", lifespan=lifespan)
    app.state.settings = config
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
    )
    register_error_handlers(app)
    app.include_router(router)
    return app


app = create_app()
