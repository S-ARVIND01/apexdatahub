"""
Phase 6 - Circuit Analysis endpoints.

Maps a stored lap onto its circuit (racing line + derived corners + DRS zones).
Geometry is derived from the racing line; see ``circuit_service`` for method and
parameters.
"""
from fastapi import APIRouter, HTTPException, Query

from backend.src.schemas.f1_schemas import CircuitTraceOut
from backend.src.services.circuit_service import CircuitService

router = APIRouter(prefix="/races", tags=["Circuit Analysis"])

_NO_TELEMETRY_HINT = (
    "No telemetry has been ingested for this selection, so the circuit cannot be mapped. "
    "Run: python run_ingest.py --season <year> --race <race> --all-drivers"
)


@router.get("/{race_id}/circuit", response_model=CircuitTraceOut)
def get_circuit_trace(
    race_id: str,
    driver_id: str = Query(..., description="Internal driver id"),
    lap: int = Query(..., ge=1, description="Lap number"),
):
    """
    Racing line for one driver/lap with derived corner markers and DRS zones.

    ``x`` / ``y`` are FastF1 position coordinates in metres; the frontend scales
    them into an SVG viewport. Corner markers are derived from heading change
    along the racing line and are labelled as derived in the UI.
    """
    trace = CircuitService.get_circuit_trace(race_id, driver_id, lap)
    if trace is None:
        raise HTTPException(
            status_code=404,
            detail=f"No circuit trace for driver '{driver_id}' lap {lap} in race '{race_id}'. {_NO_TELEMETRY_HINT}",
        )
    return trace
