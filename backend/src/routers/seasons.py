from typing import List
from fastapi import APIRouter, HTTPException
from backend.src.schemas.f1_schemas import SeasonOut, RaceSummaryOut
from backend.src.services.season_service import SeasonService
from backend.src.services.season_refresh import refresh_status

router = APIRouter(prefix="/seasons", tags=["Seasons & Calendar"])

@router.get("/refresh-status")
def get_refresh_status():
    return refresh_status()

@router.get("", response_model=List[SeasonOut])
def list_seasons():
    """Returns list of supported F1 seasons."""
    return SeasonService.get_seasons()

@router.get("/{year}/races", response_model=List[RaceSummaryOut])
def get_season_calendar(year: int):
    """Returns the full race calendar and results summary for a given season."""
    races = SeasonService.get_season_races(year)
    if not races:
        raise HTTPException(status_code=404, detail=f"No races found for season {year}")
    return races
