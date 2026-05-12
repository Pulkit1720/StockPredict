"""FastAPI application for REST and health checks (optional alongside Reflex).

Lifespan runs ``init_db()`` once at startup so SQLite tables exist before
routers handle traffic. Reflex state handlers import the same ``engine`` and
models directly; they do not go through this ASGI app unless you call HTTP.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes_portfolio import router as portfolio_router
from app.api.routes_recommendations import router as recommendations_router
from app.models.db import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Daily Stock Portfolio Recommender", lifespan=lifespan)
app.include_router(portfolio_router, prefix="/portfolio", tags=["portfolio"])
app.include_router(recommendations_router, prefix="/recommendations", tags=["recommendations"])


@app.get("/health")
def health():
    """Minimal liveness probe for load balancers and cron wrappers."""
    return {"ok": True}
