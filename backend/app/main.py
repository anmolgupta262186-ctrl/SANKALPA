from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.core.database import build_engine, build_session_factory
from app.core.email import build_email_provider
from app.core.errors import RequestIDMiddleware, register_exception_handlers
from app.core.health import router as health_router
from app.core.logging import configure_logging
from app.core.static_spa import mount_frontend_spa
from app.modules.analytics.router import router as analytics_router
from app.modules.auth.router import router as auth_router
from app.modules.auth.service import SlidingWindowRateLimiter
from app.modules.backups.router import router as backups_router
from app.modules.calendar.router import router as calendar_router
from app.modules.dashboard.router import router as dashboard_router
from app.modules.exports.router import router as exports_router
from app.modules.gamification.router import router as gamification_router
from app.modules.reflections.router import router as reflections_router
from app.modules.scoring.router import router as scoring_router
from app.modules.settings.router import router as settings_router
from app.modules.templates.router import router as templates_router
from app.modules.trackers.router import router as trackers_router
from app.modules.workspaces.router import router as workspaces_router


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
    app.state.email_provider = build_email_provider(cfg)
    app.state.reset_ip_rate_limiter = SlidingWindowRateLimiter(
        max_requests=10,
        window_seconds=900,
    )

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
    app.include_router(workspaces_router, prefix="/api/v1")
    app.include_router(trackers_router, prefix="/api/v1")
    app.include_router(templates_router, prefix="/api/v1")
    app.include_router(calendar_router, prefix="/api/v1")
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(scoring_router, prefix="/api/v1")
    app.include_router(reflections_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(gamification_router, prefix="/api/v1")
    app.include_router(backups_router, prefix="/api/v1")
    app.include_router(exports_router, prefix="/api/v1")

    if cfg.serve_frontend_dist:
        mount_frontend_spa(app, cfg.frontend_dist_dir)

    return app
