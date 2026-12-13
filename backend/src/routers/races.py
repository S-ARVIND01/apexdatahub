"""Race endpoints — overview, results, stints, pit-stops."""
from typing import List

from fastapi import APIRouter, HTTPException

from backend.src.schemas.f1_schemas import (
    AdvancedRaceOut,
    DriverBattleOut,
    DriverComparisonOut,
    LapChartOut,
    PitStopOut,
    RaceOverviewOut,
    RacePaceOut,
    RaceResultOut,
    RaceStintOut,
    TyreUsageOut,
)
from backend.src.services.race_service import RaceService
from backend.src.services.pace_service import get_race_pace
from backend.src.services.advanced_analytics import battle_analytics, race_analytics

router = APIRouter(prefix="/races", tags=["Races & Sessions"])


@router.get("/{race_id}/advanced-analytics", response_model=AdvancedRaceOut)
def advanced_analytics(race_id: str):
    data = race_analytics(race_id)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return data


@router.get("/{race_id}/battle", response_model=DriverBattleOut)
def driver_battle(race_id: str, reference: str, comparison: str):
    if reference == comparison:
        raise HTTPException(status_code=422, detail="Select two distinct drivers.")
    data = battle_analytics(race_id, reference, comparison)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return data


@router.get("/{race_id}/pace", response_model=RacePaceOut)
def race_pace(race_id: str):
    pace = get_race_pace(race_id)
    if pace is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return pace


@router.get("/{race_id}/overview", response_model=RaceOverviewOut)
def get_race_overview(race_id: str):
    """Comprehensive Grand Prix overview: podium, classification, stints, pit-stops, and weather."""
    overview = RaceService.get_race_overview(race_id)
    if overview is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return overview


@router.get("/{race_id}/results", response_model=List[RaceResultOut])
def get_race_results(race_id: str):
    """Official finishing-order classification for a race."""
    results = RaceService.get_race_results(race_id)
    if results is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return results


@router.get("/{race_id}/stints", response_model=List[RaceStintOut])
def get_race_stints(race_id: str):
    """Tyre-compound stint timeline for all drivers."""
    stints = RaceService.get_race_stints(race_id)
    if stints is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return stints


@router.get("/{race_id}/pit-stops", response_model=List[PitStopOut])
def get_race_pit_stops(race_id: str):
    """Pit-stop breakdown for a race."""
    pit_stops = RaceService.get_race_pit_stops(race_id)
    if pit_stops is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return pit_stops


@router.get("/{race_id}/lap-chart", response_model=LapChartOut)
def get_lap_chart(race_id: str):
    """Lap-by-lap position progression for all drivers in the race."""
    chart = RaceService.get_lap_chart(race_id)
    if chart is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return chart


@router.get("/{race_id}/tyre-usage", response_model=TyreUsageOut)
def get_tyre_usage(race_id: str):
    """Aggregate tyre compound breakdown across all driver stints."""
    usage = RaceService.get_tyre_usage(race_id)
    if usage is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return usage


@router.get("/{race_id}/comparison", response_model=DriverComparisonOut)
def get_driver_comparison(race_id: str, driver_a: str, driver_b: str):
    """Head-to-head performance comparison between two drivers in a race."""
    comparison = RaceService.get_driver_comparison(race_id, driver_a, driver_b)
    if comparison is None:
        raise HTTPException(
            status_code=404,
            detail=f"Comparison not found for drivers '{driver_a}' and '{driver_b}' in race '{race_id}'.",
        )
    return comparison

