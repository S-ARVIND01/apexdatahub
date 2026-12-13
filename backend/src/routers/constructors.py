"""Phase 7 - Constructor / team profile endpoints."""
from typing import List

from fastapi import APIRouter, HTTPException, Query

from backend.src.schemas.f1_schemas import ConstructorProfileOut, ConstructorSummaryOut
from backend.src.services.profile_service import ProfileService

router = APIRouter(prefix="/constructors", tags=["Driver & Team Profiles"])


@router.get("", response_model=List[ConstructorSummaryOut])
def list_constructors(year: int = Query(2024, description="Season year")):
    """Teams in the championship standings for a season, with season totals."""
    return ProfileService.list_constructors(year)


@router.get("/{constructor_id}", response_model=ConstructorProfileOut)
def get_constructor_profile(constructor_id: str, year: int | None = None):
    """Season statistics, driver contribution and race-by-race results for one team."""
    profile = ProfileService.get_constructor_profile(constructor_id, year)
    if profile is None:
        raise HTTPException(status_code=404, detail=f"Constructor '{constructor_id}' not found.")
    return profile
