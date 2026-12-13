"""Analytics router - season progression, records, comparisons."""
from typing import List, Literal

from fastapi import APIRouter, HTTPException

from backend.src.schemas.f1_schemas import PointsProgressionOut, RecordsOut, SeasonFastestLapOut
from backend.src.services.analytics_service import AnalyticsService
from backend.src.services.records_service import get_records

router = APIRouter(prefix="/analytics", tags=["Season Analytics & Insights"])


@router.get("/records", response_model=RecordsOut)
def historical_records(entity: Literal["driver", "team"] = "driver", start: int | None = None, end: int | None = None):
    if start is not None and end is not None and start > end:
        raise HTTPException(status_code=422, detail="Start season must be no later than end season.")
    return get_records(entity, start, end)


@router.get("/{year}/points-progression", response_model=PointsProgressionOut)
def get_points_progression(year: int):
    """Cumulative driver and constructor points progression across the season."""
    progression = AnalyticsService.get_points_progression(year)
    if progression is None:
        raise HTTPException(status_code=404, detail=f"Season {year} not found.")
    return progression


@router.get("/{year}/fastest-laps", response_model=List[SeasonFastestLapOut])
def get_season_fastest_laps(year: int):
    """List of fastest lap winners across each round in the season."""
    fastest_laps = AnalyticsService.get_season_fastest_laps(year)
    if fastest_laps is None:
        raise HTTPException(status_code=404, detail=f"Season {year} not found.")
    return fastest_laps
