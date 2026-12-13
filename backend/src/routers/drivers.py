"""Phase 7 - Driver profile endpoints."""
from typing import List

from fastapi import APIRouter, HTTPException, Query

from backend.src.schemas.f1_schemas import DriverProfileOut, DriverSummaryOut
from backend.src.services.profile_service import ProfileService

router = APIRouter(prefix="/drivers", tags=["Driver & Team Profiles"])


@router.get("", response_model=List[DriverSummaryOut])
def list_drivers(year: int = Query(2024, description="Season year")):
    """Drivers in the championship standings for a season, with season totals."""
    return ProfileService.list_drivers(year)


@router.get("/{driver_id}", response_model=DriverProfileOut)
def get_driver_profile(driver_id: str, year: int | None = None):
    """Season statistics and race-by-race results for one driver."""
    profile = ProfileService.get_driver_profile(driver_id, year)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Driver '{driver_id}' not found.")
    return profile
