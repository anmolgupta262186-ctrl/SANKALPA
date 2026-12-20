from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.core.database import build_engine, build_session_factory
from app.core.errors import RequestIDMiddleware, register_exception_handlers
from app.core.health import router as health_router
from app.core.logging import configure_logging
from app.modules.auth.router import router as auth_router
from app.modules.settings.router import router as settings_router


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the SANKALPA FastAPI modular monolith application."""
    cfg = settings if settings is not None else get_settings()
    configure_logging(cfg.log_level)

    engine = build_engine(cfg.database_url)
    session_factory = build_session_factory(engine)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="SANKALPA API",
        version=cfg.app_version,
        description="Personal Discipline & Performance Intelligence System — Backend API",
        lifespan=lifespan,
    )

    app.state.settings = cfg
    app.state.engine = engine
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestIDMiddleware)

    register_exception_handlers(app)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(settings_router, prefix="/api/v1")

    return app
