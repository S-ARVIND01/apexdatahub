"""
Phase 8 - Race Replay endpoint.

Serves one self-contained replay payload per race (decimated positions, the
running-order timeline, tyre / pit state and event markers) built from stored
data only - no FastF1 calls at request time. See ``replay_service`` for the
method, encoding and tunables.
"""
from fastapi import APIRouter, HTTPException

from backend.src.schemas.f1_schemas import ReplayOut
from backend.src.services.replay_service import ReplayUnavailableError, get_replay

router = APIRouter(prefix="/races", tags=["Race Replay"])

_NO_TELEMETRY_HINT = (
    "Full-race position telemetry coverage is incomplete. "
    "Run: python run_ingest.py --season <year> --race <race> --all-drivers"
)


@router.get("/{race_id}/replay", response_model=ReplayOut)
def get_race_replay(race_id: str):
    """
    Everything a full-race replay needs in one payload: decimated timed
    positions for every driver, the circuit outline, per-lap tyre / pit /
    position metadata, the changing running order and event markers.
    """
    try:
        replay = get_replay(race_id)
    except ReplayUnavailableError:
        raise HTTPException(status_code=404, detail=_NO_TELEMETRY_HINT) from None
    if replay is None:
        raise HTTPException(status_code=404, detail=f"Race '{race_id}' not found.")
    return replay
