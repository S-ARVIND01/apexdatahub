"""
Phase 6 - Circuit Analysis.

Maps a driver's lap onto the physical circuit using the position coordinates
already stored with the telemetry (``x`` / ``y`` from FastF1 position data), and
derives the geometry the roadmap asks for where it can be derived honestly:

  * **racing line**      - the stored x/y path itself (real data)
  * **derived corners**   - corners detected from heading change along that path
  * **DRS zones**         - contiguous ranges where DRS was observed open
  * **start / finish**    - the lap start point (distance = 0)

Sector boundaries are deliberately NOT derived: FastF1 lap data carries sector
*times* but not sector *positions*, so inventing them would be misleading. The
API reports only what the data supports.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    CircuitBoundsOut,
    CircuitOut,
    CircuitPointOut,
    CircuitTraceOut,
    ConstructorOut,
    DerivedCornerOut,
    DriverOut,
    DrsRangeOut,
    StartFinishOut,
)
from backend.src.services._row_builders import build_circuit, col_map
from backend.src.services.telemetry_service import stored_laps, telemetry_parquet_path

# ---------------------------------------------------------------------------
# Tunable detection parameters (documented in the README)
# ---------------------------------------------------------------------------
RESAMPLE_STEP_M = 8.0        # uniform distance grid for heading analysis
HEADING_WINDOW_STEPS = 4     # +/- 4 steps (= 32 m) per chord
CORNER_ANGLE_DEG = 5.0       # minimum chord-to-chord turn angle
CORNER_MIN_RUN = 2           # sustained samples required to accept a corner
CORNER_MERGE_M = 30.0        # merge corners closer than this along the lap
CORNER_SEVERITY_DEG = 100.0  # angle mapped to severity 1.0
DRS_MIN_LENGTH_M = 60.0      # ignore DRS blips shorter than this


# ---------------------------------------------------------------------------
# Geometry helpers (pure - unit tested directly)
# ---------------------------------------------------------------------------

def resample_path(points: List[Dict[str, Any]], step: float = RESAMPLE_STEP_M) -> List[Dict[str, float]]:
    """Resample an ordered (x, y, distance) path onto a uniform distance grid."""
    if len(points) < 2 or step <= 0:
        return [{"x": float(p["x"]), "y": float(p["y"]), "distance": float(p["distance"])} for p in points]

    out: List[Dict[str, float]] = []
    prev = points[0]
    out.append({"x": float(prev["x"]), "y": float(prev["y"]), "distance": float(prev["distance"])})
    target = float(prev["distance"]) + step

    for cur in points[1:]:
        seg = float(cur["distance"]) - float(prev["distance"])
        if seg <= 0:
            continue
        while target <= float(cur["distance"]):
            t = (target - float(prev["distance"])) / seg
            out.append({
                "x": float(prev["x"]) + t * (float(cur["x"]) - float(prev["x"])),
                "y": float(prev["y"]) + t * (float(cur["y"]) - float(prev["y"])),
                "distance": target,
            })
            target += step
        prev = cur

    if len(out) < 2:
        return [{"x": float(p["x"]), "y": float(p["y"]), "distance": float(p["distance"])} for p in points]
    return out


def turn_angles(path: List[Dict[str, float]], window: int = HEADING_WINDOW_STEPS) -> List[float]:
    """Signed turn angle in degrees at each sample, measured over +/- `window` steps."""
    angles: List[float] = []
    n = len(path)
    for i in range(n):
        a = path[max(0, i - window)]
        b = path[i]
        c = path[min(n - 1, i + window)]
        v1 = (b["x"] - a["x"], b["y"] - a["y"])
        v2 = (c["x"] - b["x"], c["y"] - b["y"])
        n1 = math.hypot(v1[0], v1[1])
        n2 = math.hypot(v2[0], v2[1])
        if n1 < 1e-6 or n2 < 1e-6:
            angles.append(0.0)
            continue
        dot = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
        cross = v1[0] * v2[1] - v1[1] * v2[0]
        angles.append(math.degrees(math.atan2(cross, dot)))
    return angles


def detect_corners(
    points: List[Dict[str, Any]],
    step: float = RESAMPLE_STEP_M,
    window: int = HEADING_WINDOW_STEPS,
    threshold_deg: float = CORNER_ANGLE_DEG,
    min_run: int = CORNER_MIN_RUN,
    merge_m: float = CORNER_MERGE_M,
    severity_deg: float = CORNER_SEVERITY_DEG,
) -> List[Dict[str, Any]]:
    """
    Derive corner markers from the racing line.

    Returns a list of ``{index, apex_x, apex_y, distance, severity}`` where
    ``severity`` is the apex turn angle normalised to 0..1. Pure function.
    """
    path = resample_path(points, step)
    if len(path) < (2 * window + 1):
        return []

    angles = turn_angles(path, window)
    candidates: List[Dict[str, Any]] = []

    i = 0
    n = len(path)
    while i < n:
        if abs(angles[i]) >= threshold_deg:
            j = i
            peak = i
            while j < n and abs(angles[j]) >= threshold_deg:
                if abs(angles[j]) > abs(angles[peak]):
                    peak = j
                j += 1
            if (j - i) >= min_run:
                apex = path[peak]
                candidates.append({
                    "apex_x": round(apex["x"], 2),
                    "apex_y": round(apex["y"], 2),
                    "distance": round(apex["distance"], 1),
                    "severity": round(min(1.0, abs(angles[peak]) / severity_deg), 3),
                })
            i = j
        else:
            i += 1

    # Merge corners that are close together along the lap.
    merged: List[Dict[str, Any]] = []
    for corner in candidates:
        if merged and (corner["distance"] - merged[-1]["distance"]) < merge_m:
            if corner["severity"] > merged[-1]["severity"]:
                merged[-1] = corner
        else:
            merged.append(corner)

    for idx, corner in enumerate(merged, start=1):
        corner["index"] = idx
    return merged


def drs_ranges(points: List[Dict[str, Any]], min_length_m: float = DRS_MIN_LENGTH_M) -> List[Dict[str, float]]:
    """Contiguous distance ranges where DRS was observed open (long enough to matter)."""
    ranges: List[Dict[str, float]] = []
    start: Optional[float] = None

    for point in points:
        is_open = bool(point.get("drs_open"))
        distance = float(point["distance"])
        if is_open and start is None:
            start = distance
        elif not is_open and start is not None:
            if distance - start >= min_length_m:
                ranges.append({"start_distance": round(start, 1), "end_distance": round(distance, 1)})
            start = None

    if start is not None and points:
        last = float(points[-1]["distance"])
        if last - start >= min_length_m:
            ranges.append({"start_distance": round(start, 1), "end_distance": round(last, 1)})
    return ranges


def _bounds(points: List[Dict[str, Any]]) -> Tuple[float, float, float, float]:
    xs = [float(p["x"]) for p in points]
    ys = [float(p["y"]) for p in points]
    return min(xs), max(xs), min(ys), max(ys)


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------

def _read_points(race_id: str, driver_id: str, lap_number: int) -> List[Dict[str, Any]]:
    """Read one lap's racing line (x/y + channels) from that driver's Parquet file."""
    path = telemetry_parquet_path(race_id, driver_id)
    if not path.exists():
        return []

    import pandas as pd  # local import keeps API start-up lean

    try:
        frame = pd.read_parquet(path, filters=[("lap_number", "==", int(lap_number))], engine="pyarrow")
    except Exception:
        frame = pd.read_parquet(path, engine="pyarrow")
        frame = frame[frame["lap_number"] == int(lap_number)]

    if frame is None or frame.empty:
        return []

    frame = frame.dropna(subset=["x", "y", "distance"]).sort_values("distance")
    return [
        {
            "x": float(row.x),
            "y": float(row.y),
            "distance": float(row.distance),
            "time": float(row.time) if pd.notna(getattr(row, "time", None)) and math.isfinite(row.time) else None,
            "speed": float(row.speed),
            "throttle": float(row.throttle),
            "brake": float(row.brake),
            "rpm": float(row.rpm),
            "gear": int(row.gear),
            "drs": int(row.drs) if pd.notna(row.drs) else None,
            "drs_open": bool(row.drs_open) if pd.notna(row.drs) and pd.notna(row.drs_open) else None,
        }
        for row in frame.itertuples()
    ]


def _fetch_circuit(conn, race_id: str) -> Optional[CircuitOut]:
    cursor = conn.execute(
        """
        SELECT c.circuit_id, c.circuit_name, c.country, c.city, c.length_km,
               c.corners, c.drs_zones, c.lap_record_time, c.lap_record_driver,
               c.lap_record_year
        FROM races r
        LEFT JOIN circuits c ON r.circuit_id = c.circuit_id
        WHERE r.race_id = ?
        """,
        [race_id],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return build_circuit({name: raw[idx] for name, idx in columns.items()})


def _fetch_identity(conn, driver_id: str) -> Optional[Tuple[DriverOut, ConstructorOut]]:
    cursor = conn.execute(
        """
        SELECT d.driver_id, d.driver_number, d.code, d.first_name, d.last_name,
               d.full_name, d.nationality, d.team_id,
               c.constructor_id, c.name, c.full_name AS constructor_full_name,
               c.nationality AS constructor_nationality, c.color_hex,
               c.secondary_color_hex
        FROM drivers d
        LEFT JOIN constructors c ON d.team_id = c.constructor_id
        WHERE d.driver_id = ?
        """,
        [driver_id],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    row = {name: raw[idx] for name, idx in columns.items()}

    driver = DriverOut(
        driver_id=row["driver_id"],
        driver_number=row["driver_number"],
        code=row["code"] or "",
        first_name=row["first_name"] or "",
        last_name=row["last_name"] or "",
        full_name=row["full_name"] or "",
        nationality=row["nationality"] or "",
        team_id=row["team_id"],
    )
    constructor = ConstructorOut(
        constructor_id=row["constructor_id"] or "",
        name=row["name"] or "",
        full_name=row["constructor_full_name"] or "",
        nationality=row["constructor_nationality"] or "",
        color_hex=row["color_hex"] or "#CCCCCC",
        secondary_color_hex=row["secondary_color_hex"],
    )
    return driver, constructor


def _fetch_lap(conn, race_id: str, driver_id: str, lap_number: int) -> Optional[Dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT lap_number, lap_time_sec, lap_time_str, compound
        FROM laps
        WHERE race_id = ? AND driver_id = ? AND lap_number = ?
        """,
        [race_id, driver_id, int(lap_number)],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return {name: raw[idx] for name, idx in columns.items()}


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class CircuitService:
    """Circuit Analysis queries (Phase 6)."""

    @staticmethod
    def get_circuit_trace(race_id: str, driver_id: str, lap_number: int) -> Optional[CircuitTraceOut]:
        """One lap mapped onto its circuit, plus derived corners and DRS zones."""
        with db_session() as conn:
            circuit = _fetch_circuit(conn, race_id)
            if circuit is None:
                return None
            identity = _fetch_identity(conn, driver_id)
            if identity is None:
                return None
            lap = _fetch_lap(conn, race_id, driver_id, lap_number)
            if lap is None:
                return None

        driver, constructor = identity
        if lap_number not in stored_laps(race_id, driver_id)[1]:
            return None
        points = _read_points(race_id, driver_id, lap_number)
        if not points:
            return None

        min_x, max_x, min_y, max_y = _bounds(points)
        corners = detect_corners(points)
        ranges = drs_ranges(points)
        first = points[0]

        return CircuitTraceOut(
            race_id=race_id,
            circuit=circuit,
            driver=driver,
            constructor=constructor,
            lap_number=int(lap["lap_number"]),
            lap_time_sec=lap.get("lap_time_sec"),
            lap_time_str=lap.get("lap_time_str"),
            compound=lap.get("compound"),
            lap_distance=round(points[-1]["distance"], 1),
            max_speed=round(max(p["speed"] for p in points), 1),
            bounds=CircuitBoundsOut(min_x=min_x, max_x=max_x, min_y=min_y, max_y=max_y),
            start_finish=StartFinishOut(x=first["x"], y=first["y"], distance=first["distance"]),
            derived_corners=[DerivedCornerOut(**corner) for corner in corners],
            drs_ranges=[DrsRangeOut(**rng) for rng in ranges],
            points=[CircuitPointOut(**point) for point in points],
        )
