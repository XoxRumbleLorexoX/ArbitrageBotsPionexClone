"""Application entrypoint for the FastAPI server."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from api.router import router as api_router
from api.security import rate_limit_identifier
from database import init_db
from observability.logging import configure_logging
from observability.metrics import metrics_router
from ui.router import router as ui_router
from workers.orchestrator import StrategyOrchestrator


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""

    configure_logging()
    limiter = Limiter(key_func=rate_limit_identifier, default_limits=["60/minute"])
    orchestrator = StrategyOrchestrator()

    app = FastAPI(title="UK Grid & Arbitrage Bot", version="0.2.0")
    app.state.limiter = limiter
    app.state.orchestrator = orchestrator
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)

    app.include_router(api_router, prefix="/api")
    app.include_router(ui_router)
    app.include_router(metrics_router)

    @app.on_event("startup")
    async def on_startup() -> None:
        await init_db()
        await orchestrator.start()
        logging.getLogger(__name__).info("Application startup complete")

    @app.on_event("shutdown")
    async def on_shutdown() -> None:
        await orchestrator.stop()
        logging.getLogger(__name__).info("Application shutdown complete")

    return app


app = create_app()
