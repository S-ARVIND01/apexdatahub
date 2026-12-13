from fastapi import APIRouter
from backend.src.core.config import settings
from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import HealthCheckOut

router = APIRouter(tags=["Health"])

@router.get("/health", response_model=HealthCheckOut)
def health_check():
    db_ok = False
    total_races = 0
    total_seasons = 0
    try:
        with db_session() as conn:
            r = conn.execute("SELECT COUNT(*) FROM races").fetchone()
            total_races = r[0] if r else 0
            s = conn.execute("SELECT COUNT(*) FROM seasons").fetchone()
            total_seasons = s[0] if s else 0
            db_ok = True
    except Exception:
        db_ok = False

    return HealthCheckOut(
        status="healthy" if db_ok else "degraded",
        version=settings.VERSION,
        database_connected=db_ok,
        total_races_loaded=total_races,
        total_seasons_loaded=total_seasons
    )
