"""
ApexDataHub — FastAPI application entry point.

To start the server, run from the **project root**:
    python run.py --reload

Or with uvicorn directly (also from project root):
    uvicorn backend.main:app --reload --port 8000
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from backend.src.core.config import settings
from backend.src.core.database import init_db, db_session
from backend.src.pipeline.seed_data import load_seed_data
from backend.src.services.season_refresh import start_refresh_worker
from backend.src.routers import (
    health,
    seasons,
    races,
    standings,
    analytics,
    telemetry,
    circuit,
    drivers,
    constructors,
    replay,
)


def _seed_needed() -> bool:
    """Return True if the database has no season rows (first-run or wiped DB)."""
    with db_session() as conn:
        count = conn.execute("SELECT COUNT(*) FROM seasons").fetchone()[0]
        return count == 0


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if _seed_needed():
        load_seed_data()
    stop = start_refresh_worker() if settings.SEASON_REFRESH_ENABLED else None
    try:
        yield
    finally:
        if stop is not None:
            stop.set()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "High-performance historical Formula 1 race intelligence, "
        "analytics, telemetry, and replay platform."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Phase 8: replay payloads are the app's largest responses; gzip keeps them
# comfortably inside a browser-friendly size without touching small replies.
# Level 1 (~0.06 s for the 3.8 MB payload on this machine, 47% size reduction)
# is chosen over level 6 (~0.5 s, 59%): the extra bytes are cheaper than the
# CPU time for this local-first dashboard.
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=1)

app.include_router(health.router, prefix=settings.API_V1_STR)
app.include_router(seasons.router, prefix=settings.API_V1_STR)
app.include_router(races.router, prefix=settings.API_V1_STR)
app.include_router(standings.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(telemetry.router, prefix=settings.API_V1_STR)
app.include_router(circuit.router, prefix=settings.API_V1_STR)
app.include_router(drivers.router, prefix=settings.API_V1_STR)
app.include_router(constructors.router, prefix=settings.API_V1_STR)
app.include_router(replay.router, prefix=settings.API_V1_STR)

