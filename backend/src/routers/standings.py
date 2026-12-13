from typing import List
from fastapi import APIRouter, HTTPException
from backend.src.schemas.f1_schemas import DriverStandingOut, ConstructorStandingOut
from backend.src.services.standings_service import StandingsService

router = APIRouter(prefix="/standings", tags=["Championship Standings"])

@router.get("/{year}/drivers", response_model=List[DriverStandingOut])
def get_driver_standings(year: int):
    """Returns driver world championship standings for a given year."""
    standings = StandingsService.get_driver_standings(year)
    if not standings:
        raise HTTPException(status_code=404, detail=f"No driver standings found for season {year}")
    return standings

@router.get("/{year}/constructors", response_model=List[ConstructorStandingOut])
def get_constructor_standings(year: int):
    """Returns constructor world championship standings for a given year."""
    standings = StandingsService.get_constructor_standings(year)
    if not standings:
        raise HTTPException(status_code=404, detail=f"No constructor standings found for season {year}")
    return standings
