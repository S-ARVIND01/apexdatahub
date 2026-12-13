"""
Phase 5 - Telemetry endpoints.

Lap-level technical analysis: speed, throttle, brake, RPM, gear, DRS and
distance along the lap, plus synchronized two-driver comparison.
"""
from typing import List

from fastapi import APIRouter, HTTPException, Query

from backend.src.schemas.f1_schemas import (
    TelemetryComparisonOut,
    TelemetryDriverOut,
    TelemetryLapListOut,
    TelemetryStatusOut,
    TelemetryTraceOut,
)
from backend.src.services.telemetry_ingest_service import TelemetryIngestManager
from backend.src.services.telemetry_service import TelemetryService

router = APIRouter(prefix="/races", tags=["Telemetry"])

_NO_TELEMETRY_HINT = (
    "Open the Telemetry tab to fetch any missing race telemetry."
)


@router.get("/{race_id}/telemetry/status", response_model=TelemetryStatusOut)
def get_telemetry_status(race_id: str, driver_id: str | None = None):
    """Check whether telemetry is stored or currently being ingested for a race."""
    status = TelemetryIngestManager.get_status(race_id, driver_id)
    if status.get("status") == "not_found":
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return status


@router.post("/{race_id}/telemetry/ingest", response_model=TelemetryStatusOut)
def trigger_telemetry_ingest(race_id: str, only_if_missing: bool = False, driver_id: str | None = None):
    """Trigger background telemetry ingestion for a race directly from the app."""
    status = TelemetryIngestManager.start_ingestion(race_id, only_if_missing=only_if_missing, driver_id=driver_id)
    if status.get("status") == "not_found":
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return status


@router.get("/{race_id}/telemetry/drivers", response_model=List[TelemetryDriverOut])
def get_telemetry_drivers(race_id: str, position: bool = False, include_classified: bool = False):
    """Drivers that have telemetry samples stored for this race.

    Returns an empty list (200) when the race exists but has no ingested
    telemetry — the frontend derives ``available=false`` from the empty list.
    404 is reserved exclusively for an unknown race_id.
    """
    drivers = TelemetryService.list_drivers(race_id, position=position, include_classified=include_classified)
    if drivers is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return drivers  # [] when telemetry not yet ingested — frontend handles this


@router.get("/{race_id}/telemetry/laps", response_model=TelemetryLapListOut)
def get_telemetry_laps(race_id: str, driver_id: str = Query(..., description="Internal driver id"), position: bool = False):
    """Selectable laps for one driver in a race."""
    laps = TelemetryService.list_laps(race_id, driver_id, position=position)
    if laps is None:
        raise HTTPException(
            status_code=404,
            detail=f"No telemetry laps for driver '{driver_id}' in race '{race_id}'. {_NO_TELEMETRY_HINT}",
        )
    return laps


@router.get("/{race_id}/telemetry", response_model=TelemetryTraceOut)
def get_telemetry_trace(
    race_id: str,
    driver_id: str = Query(..., description="Internal driver id"),
    lap: int = Query(..., ge=1, description="Lap number"),
):
    """Full telemetry trace (speed/throttle/brake/RPM/gear/DRS vs distance) for one lap."""
    trace = TelemetryService.get_trace(race_id, driver_id, lap)
    if trace is None:
        raise HTTPException(
            status_code=404,
            detail=f"No telemetry for driver '{driver_id}' lap {lap} in race '{race_id}'. {_NO_TELEMETRY_HINT}",
        )
    return trace


@router.get("/{race_id}/telemetry/compare", response_model=TelemetryComparisonOut)
def compare_telemetry(
    race_id: str,
    driver_a: str = Query(..., description="Internal driver id (A)"),
    lap_a: int = Query(..., ge=1, description="Lap number (A)"),
    driver_b: str = Query(..., description="Internal driver id (B)"),
    lap_b: int = Query(..., ge=1, description="Lap number (B)"),
):
    """Two synchronized telemetry traces for head-to-head lap analysis."""
    comparison = TelemetryService.get_comparison(race_id, driver_a, lap_a, driver_b, lap_b)
    if comparison is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Comparison unavailable for '{driver_a}' lap {lap_a} vs '{driver_b}' lap {lap_b} "
                f"in race '{race_id}'. {_NO_TELEMETRY_HINT}"
            ),
        )
    return comparison
