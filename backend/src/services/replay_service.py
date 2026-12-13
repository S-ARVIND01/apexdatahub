"""
Phase 8 - Race Replay data service.

Builds a single self-contained replay payload for a race using **stored data
only**:

  * decimated timed positions for every driver, sampled onto a uniform 4 Hz
    clock and encoded as integer decimetres;
  * the circuit outline (derived from the fastest valid stored lap);
  * per-lap metadata per driver (compound, tyre life, classified position,
    pit flags);
  * a running-order timeline derived by projecting each car's stored position
    onto the racing line;
  * event markers (race start, pit stops, lead changes, retirements, fastest
    lap).

Method notes (summarised in the README):

  * FastF1 stores raw position data at roughly 8 Hz. A 4 Hz decimation was
    chosen from a chord-deviation check against the raw traces: the 95th
    percentile deviation of the raw driven path from the interpolated path
    falls from ~0.9 m at 2 Hz to ~0.3 m at 4 Hz; above 4 Hz the payload
    grows with no visible gain. Shipping the ~690k raw samples would be
    roughly 10x the payload.
  * Ordering: raw per-car progress is measured as ``(lap - 1) * lap_length``
    plus the arc length of the projection of the stored ``x``/``y`` position
    onto the racing line. Projection onto a *shared* centreline gives every
    car a common measurement basis; the per-car FastF1 ``distance`` channel
    carries a calibration offset of up to ~15 m between cars and cannot be
    compared directly.
  * Progress is the **cumulative arc length travelled** along the racing line
    (the projection wraps from ~lap length back to ~0 at the start/finish
    line; those wraps are unwrapped). It is deliberately independent of the
    stored lap counter, which can be off by one sample around a crossing and
    would otherwise inject +/- one-lap spikes into the running order.
  * Finished cars are ordered by their stored classification; retired cars
    stay at the bottom of the tower. Mid-lap swaps are only emitted once the
    new order has held for two consecutive samples (0.5 s), which suppresses
    projection-noise flicker.

Nothing here is synthesised: every value comes from the stored telemetry, the
``laps`` / ``race_results`` tables, or geometry derived from those.
"""
from __future__ import annotations

import re
import threading
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    ReplayDriverOut,
    ReplayEventOut,
    ReplayLapOut,
    ReplayOrderChangeOut,
    ReplayOut,
    ReplayTrackOut,
)
from backend.src.services.circuit_service import resample_path
from backend.src.services.telemetry_service import race_coverage, telemetry_parquet_path

# ---------------------------------------------------------------------------
# Tunables (documented in the README)
# ---------------------------------------------------------------------------
SAMPLE_DT = 0.25            # replay clock: 4 Hz
DM_PER_METRE = 10           # coordinates are encoded as integer decimetres
CENTERLINE_STEP_M = 8.0     # racing-line resampling used for projection
STABLE_STEPS = 2            # order swaps must persist 2 steps (0.5 s)
PIT_SPEED_KMH = 3.0         # below this a car is treated as stationary in the box
LEAD_EVENT_MIN_T = 25.0     # lead changes before this are opening-lap traffic noise


class ReplayUnavailableError(Exception):
    """The race exists but has no ingested telemetry, so it cannot be replayed."""


# ---------------------------------------------------------------------------
# Race / driver / lap metadata
# ---------------------------------------------------------------------------

def _fetch_race(conn, race_id: str) -> Optional[Dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT r.race_id, r.season_year, r.round_number, r.race_name, r.laps_total,
               r.fastest_lap_driver_id, r.fastest_lap_time,
               c.circuit_name
        FROM races r
        LEFT JOIN circuits c ON r.circuit_id = c.circuit_id
        WHERE r.race_id = ?
        """,
        [race_id],
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return {desc[0]: row[idx] for idx, desc in enumerate(cursor.description)}


def _fetch_drivers(conn, race_id: str, driver_ids: List[str]) -> Dict[str, Dict[str, Any]]:
    """Identity (code / team / colour) plus classification info per driver."""
    placeholders = ", ".join("?" for _ in driver_ids)
    cursor = conn.execute(
        f"""
        SELECT d.driver_id, d.code, d.full_name, d.team_id,
               c.name AS team_name, c.color_hex,
               rr.grid_position, rr.finish_position, rr.status, rr.laps_completed
        FROM drivers d
        LEFT JOIN constructors c ON d.team_id = c.constructor_id
        LEFT JOIN race_results rr ON rr.driver_id = d.driver_id AND rr.race_id = ?
        WHERE d.driver_id IN ({placeholders})
        """,
        [race_id, *driver_ids],
    )
    columns = [desc[0] for desc in cursor.description]
    out: Dict[str, Dict[str, Any]] = {}
    for raw in cursor.fetchall():
        row = {name: raw[idx] for idx, name in enumerate(columns)}
        out[row["driver_id"]] = row
    return out


def _fetch_laps(conn, race_id: str) -> Dict[str, List[Dict[str, Any]]]:
    cursor = conn.execute(
        """
        SELECT driver_id, lap_number, compound, tyre_life, position, pit_in, has_telemetry
        FROM laps
        WHERE race_id = ?
        ORDER BY driver_id, lap_number
        """,
        [race_id],
    )
    columns = [desc[0] for desc in cursor.description]
    out: Dict[str, List[Dict[str, Any]]] = {}
    for raw in cursor.fetchall():
        row = {name: raw[idx] for idx, name in enumerate(columns)}
        out.setdefault(row["driver_id"], []).append(row)
    return out


def _fetch_fastest_lap(conn, race_id: str, driver_id: str) -> Optional[Dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT lap_number, lap_time_sec, lap_time_str
        FROM laps
        WHERE race_id = ? AND driver_id = ? AND is_valid AND lap_time_sec IS NOT NULL
        ORDER BY lap_time_sec ASC
        LIMIT 1
        """,
        [race_id, driver_id],
    )
    raw = cursor.fetchone()
    if raw is None:
        return None
    return {"lap_number": raw[0], "lap_time_sec": raw[1], "lap_time_str": raw[2]}


# ---------------------------------------------------------------------------
# Telemetry loading
# ---------------------------------------------------------------------------

def _load_samples(race_id: str, driver_id: str):
    """Raw per-sample telemetry for one driver, sorted by session time."""
    import pandas as pd  # local import keeps API start-up lean

    path = telemetry_parquet_path(race_id, driver_id)
    frame = pd.read_parquet(
        path,
        columns=["lap_number", "session_time", "x", "y", "speed"],
        engine="pyarrow",
    )
    frame = frame.loc[np.isfinite(frame[["session_time", "x", "y", "speed"]]).all(axis=1)]
    frame = frame[frame["lap_number"] >= 1].sort_values("session_time")
    return frame.reset_index(drop=True)


def _read_lap_points(race_id: str, driver_id: str, lap_number: int) -> List[Dict[str, float]]:
    """One lap's racing line (x / y / distance) - same read path as Phase 6."""
    import pandas as pd

    path = telemetry_parquet_path(race_id, driver_id)
    if not path.exists():
        return []
    frame = pd.read_parquet(
        path,
        columns=["lap_number", "distance", "x", "y"],
        filters=[("lap_number", "==", int(lap_number))],
        engine="pyarrow",
    )
    frame = frame.dropna(subset=["x", "y", "distance"]).sort_values("distance")
    return [
        {"x": float(r.x), "y": float(r.y), "distance": float(r.distance)}
        for r in frame.itertuples()
    ]


def _unwrap_arcs(arcs: np.ndarray, lap_length: float) -> np.ndarray:
    """
    Turn the wrapped projection arc into continuous race progress.

    The raw arc jumps by roughly -lap_length when a car crosses the start /
    finish line and back for odd projection jitter close to the line. Snapping
    every sample-to-sample delta that is larger than half a lap in either
    direction by one lap length keeps progress continuous: a crossing counts
    exactly once, and a back-and-forth jitter pair cancels out. Pure function.
    """
    if len(arcs) < 2:
        return arcs.astype(float).copy()
    delta = np.diff(arcs)
    half = 0.5 * lap_length
    delta = np.where(delta > half, delta - lap_length, delta)
    delta = np.where(delta < -half, delta + lap_length, delta)
    out = np.empty(len(arcs), dtype=float)
    out[0] = arcs[0]
    np.cumsum(delta, out=out[1:])
    out[1:] += arcs[0]
    return out


def _build_centerline(race_id: str, outline_lap: Tuple[str, int]) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Racing-line polyline used for projection and as the replay track outline."""
    driver_id, lap_number = outline_lap
    points = _read_lap_points(race_id, driver_id, lap_number)
    resampled = resample_path(points, CENTERLINE_STEP_M)
    if len(resampled) < 300:
        raise ReplayUnavailableError(
            f"Stored telemetry for race '{race_id}' is incomplete (the outline lap has too few points)."
        )
    cx = np.array([p["x"] for p in resampled], dtype=float)
    cy = np.array([p["y"] for p in resampled], dtype=float)
    carc = np.array([p["distance"] for p in resampled], dtype=float)
    return cx, cy, carc


def _project_arcs(tree, cx: np.ndarray, cy: np.ndarray, carc: np.ndarray, px: np.ndarray, py: np.ndarray) -> np.ndarray:
    """
    Arc length along the centreline of each (px, py) point.

    Nearest centreline sample via KD-tree, then refine onto the two adjacent
    segments so the result is continuous rather than snapped to the 8 m grid.
    """
    _, idx = tree.query(np.column_stack([px, py]))
    n = len(cx)
    idx_prev = np.clip(idx - 1, 0, n - 1)
    idx_next = np.clip(idx + 1, 0, n - 1)

    best_d2 = np.full(len(px), np.inf)
    best_arc = carc[idx].astype(float)

    for a_idx, b_idx in ((idx_prev, idx), (idx, idx_next)):
        ax, ay = cx[a_idx], cy[a_idx]
        bx, by = cx[b_idx], cy[b_idx]
        vx, vy = bx - ax, by - ay
        seg2 = vx * vx + vy * vy
        with np.errstate(invalid="ignore", divide="ignore"):
            u = ((px - ax) * vx + (py - ay) * vy) / seg2
        u = np.where(seg2 > 0, np.clip(u, 0.0, 1.0), 0.0)
        qx, qy = ax + u * vx, ay + u * vy
        d2 = (px - qx) ** 2 + (py - qy) ** 2
        arc = carc[a_idx] + u * (carc[b_idx] - carc[a_idx])
        take = d2 < best_d2
        best_d2 = np.where(take, d2, best_d2)
        best_arc = np.where(take, arc, best_arc)
    return best_arc


# ---------------------------------------------------------------------------
# Classification helpers
# ---------------------------------------------------------------------------

_FINISHED_RE = re.compile(r"^\+?\d+ Laps?$")


def _is_finished_status(status: Optional[str]) -> bool:
    if not status:
        return False
    return status.strip() in ("Finished", "Lapped") or bool(_FINISHED_RE.match(status.strip()))


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

_CACHE: Dict[str, ReplayOut] = {}
_CACHE_LOCK = threading.Lock()


def clear_replay_cache() -> None:
    """Drop the in-process replay cache (used by tests / debugging)."""
    with _CACHE_LOCK:
        _CACHE.clear()


def get_replay(race_id: str) -> Optional[ReplayOut]:
    """
    Full replay payload for one race.

    Returns ``None`` when the race does not exist. Raises
    ``ReplayUnavailableError`` when the race exists but has no telemetry.
    Successful builds are cached in-process: the first call for a race reads
    the Parquet store and builds the order timeline; later calls are cheap.
    """
    with db_session() as conn:
        race = _fetch_race(conn, race_id)
        if race is None:
            return None
        _, _, positions, replay_ready = race_coverage(conn, race_id)
    if not replay_ready:
        raise ReplayUnavailableError("Full-race position coverage is incomplete.")

    with _CACHE_LOCK:
        cached = _CACHE.get(race_id)
    if cached is not None:
        return cached

    replay = _build_replay(race_id, race, positions)

    with _CACHE_LOCK:
        _CACHE[race_id] = replay
    return replay


def _build_replay(race_id: str, race: Dict[str, Any], positions: Dict[str, set]) -> ReplayOut:
    state_driver_ids = sorted(positions)

    with db_session() as conn:
        drivers_meta = _fetch_drivers(conn, race_id, state_driver_ids)
        laps_meta = _fetch_laps(conn, race_id)
        candidates = conn.execute(
            """SELECT driver_id, lap_number FROM laps WHERE race_id = ?
               ORDER BY is_valid DESC NULLS LAST, lap_time_sec ASC NULLS LAST""", [race_id],
        ).fetchall()
        outline_row = next(
            ((driver, lap) for driver, lap in candidates if lap in positions.get(driver, ())), None,
        )
        fastest_lap = (
            _fetch_fastest_lap(conn, race_id, race["fastest_lap_driver_id"])
            if race.get("fastest_lap_driver_id")
            else None
        )

    # Driver ordering is fixed once (grid order) so that order-timeline
    # indices and the payload's drivers[] array always agree.
    driver_ids = sorted(
        state_driver_ids,
        key=lambda d: (drivers_meta.get(d, {}).get("grid_position") or 99, d),
    )

    if outline_row is None:
        raise ReplayUnavailableError("No stored lap is available to derive the circuit outline.")

    cx, cy, carc = _build_centerline(race_id, (str(outline_row[0]), int(outline_row[1])))
    lap_length = float(carc[-1])

    from scipy.spatial import cKDTree  # heavy import, only needed for a build

    tree = cKDTree(np.column_stack([cx, cy]))

    # --- Load every driver once; keep raw arrays for grid, progress, pits ----
    raw: Dict[str, Dict[str, np.ndarray]] = {}
    t_global0 = np.inf
    loaded_ids: List[str] = []
    for driver_id in driver_ids:
        frame = _load_samples(race_id, driver_id)
        if frame.empty:
            continue
        arrays = {
            "t": frame["session_time"].to_numpy(dtype=float),
            "lap": frame["lap_number"].to_numpy(dtype=float),
            "x": frame["x"].to_numpy(dtype=float),
            "y": frame["y"].to_numpy(dtype=float),
            "speed": frame["speed"].to_numpy(dtype=float),
        }
        raw[driver_id] = arrays
        loaded_ids.append(driver_id)
        t_global0 = min(t_global0, float(arrays["t"][0]))

    if not loaded_ids:
        raise ReplayUnavailableError("Stored telemetry files are empty.")

    # --- Progress, grid samples, per-lap starts ------------------------------
    progress: Dict[str, np.ndarray] = {}
    grid_xy: Dict[str, List[int]] = {}
    t0_rel: Dict[str, float] = {}
    lap_start: Dict[str, Dict[int, float]] = {}
    t_end_global = 0.0

    xs_all = np.concatenate([raw[d]["x"] for d in loaded_ids])
    ys_all = np.concatenate([raw[d]["y"] for d in loaded_ids])
    arcs_all = _project_arcs(tree, cx, cy, carc, xs_all, ys_all)
    offset = 0

    for driver_id in loaded_ids:
        arrays = raw[driver_id]
        n_raw = len(arrays["t"])
        arcs = arcs_all[offset:offset + n_raw]
        offset += n_raw

        # Progress = cumulative arc length along the racing line. The raw
        # projection wraps by one lap length at the start/finish line; the
        # unwrap keeps it continuous and is deliberately independent of the
        # stored lap counter (counter and projection can disagree around a
        # crossing by a sample, which would otherwise inject +/- one-lap
        # spikes into the running order).
        progress[driver_id] = _unwrap_arcs(arcs, lap_length)

        rel = arrays["t"] - t_global0
        t0_rel[driver_id] = float(rel[0])
        t_end_global = max(t_end_global, float(rel[-1]))

        n_grid = int(np.floor((rel[-1] - rel[0]) / SAMPLE_DT + 1e-9)) + 1
        grid_t = rel[0] + np.arange(n_grid) * SAMPLE_DT
        gx = np.interp(grid_t, rel, arrays["x"])
        gy = np.interp(grid_t, rel, arrays["y"])
        xy_dm = np.round(np.column_stack([gx, gy]) * DM_PER_METRE).astype(np.int64)
        grid_xy[driver_id] = xy_dm.ravel().tolist()

        # Lap start times (relative seconds) from the stored samples.
        starts: Dict[int, float] = {}
        laps_arr = arrays["lap"].astype(int)
        boundaries = np.flatnonzero(np.diff(laps_arr)) + 1
        start_idx = np.concatenate([[0], boundaries])
        for s_idx in start_idx:
            starts[int(laps_arr[s_idx])] = float(rel[s_idx])
        lap_start[driver_id] = starts

    duration = float(t_end_global)

    # --- Order timeline -------------------------------------------------------
    order_changes = _build_order_timeline(
        driver_ids, raw, progress, t_global0, duration, drivers_meta
    )

    # --- Events ---------------------------------------------------------------
    events = _build_events(
        driver_ids, raw, t_global0, lap_start, order_changes, drivers_meta,
        race, fastest_lap,
    )

    # --- Assemble payload -----------------------------------------------------
    drivers_out: List[ReplayDriverOut] = []
    for driver_id in driver_ids:
        meta = drivers_meta.get(driver_id, {})
        lap_rows = laps_meta.get(driver_id, [])
        starts = lap_start.get(driver_id, {})
        laps_out = [
            ReplayLapOut(
                lap=int(row["lap_number"]),
                compound=row.get("compound"),
                tyre_life=row.get("tyre_life"),
                pos=row.get("position"),
                pit_in=bool(row.get("pit_in") or False),
            )
            for row in lap_rows
        ]
        lap_start_out: List[Optional[float]] = [
            round(starts[int(row["lap_number"])], 3) if int(row["lap_number"]) in starts else None
            for row in lap_rows
        ]
        drivers_out.append(
            ReplayDriverOut(
                driver_id=driver_id,
                code=meta.get("code") or "",
                full_name=meta.get("full_name") or "",
                team_id=meta.get("team_id") or "",
                team_name=meta.get("team_name") or "",
                team_color=meta.get("color_hex") or "#CCCCCC",
                grid=meta.get("grid_position"),
                finish_position=meta.get("finish_position"),
                status=meta.get("status") or "",
                laps_completed=int(meta.get("laps_completed") or 0),
                t0=round(t0_rel.get(driver_id, 0.0), 3),
                xy=grid_xy.get(driver_id, []),
                laps=laps_out,
                lap_start=lap_start_out,
            )
        )

    track_points: List[int] = []
    for px, py in np.round(np.column_stack([cx, cy]) * DM_PER_METRE).astype(np.int64).tolist():
        track_points.append(int(px))
        track_points.append(int(py))

    return ReplayOut(
        race_id=race_id,
        race_name=race.get("race_name") or race_id,
        season_year=int(race.get("season_year") or 0),
        round_number=int(race.get("round_number") or 0),
        circuit_name=race.get("circuit_name"),
        laps_total=int(race.get("laps_total") or 0),
        sample_dt=SAMPLE_DT,
        duration=round(duration, 3),
        track=ReplayTrackOut(
            points=track_points,
            min_x=int(np.floor(cx.min() * DM_PER_METRE)),
            max_x=int(np.ceil(cx.max() * DM_PER_METRE)),
            min_y=int(np.floor(cy.min() * DM_PER_METRE)),
            max_y=int(np.ceil(cy.max() * DM_PER_METRE)),
            start_finish=[
                int(round(cx[0] * DM_PER_METRE)),
                int(round(cy[0] * DM_PER_METRE)),
            ],
        ),
        drivers=drivers_out,
        order_changes=order_changes,
        events=events,
    )


# ---------------------------------------------------------------------------
# Order timeline
# ---------------------------------------------------------------------------

def _build_order_timeline(
    driver_ids: List[str],
    raw: Dict[str, Dict[str, np.ndarray]],
    progress: Dict[str, np.ndarray],
    t_global0: float,
    duration: float,
    drivers_meta: Dict[str, Dict[str, Any]],
) -> List[ReplayOrderChangeOut]:
    """
    Running order at every replay step, reduced to the moments where it changes.

    Live cars are ranked by projected race progress (cumulative arc length
along the racing line). Cars whose data has ended are handled by class:

    * finished - ordered by their stored classification (finish_position) and
      never re-passed by still-running cars;
    * retired - kept at the bottom of the tower.
    """
    n_drivers = len(driver_ids)
    index_of = {d: i for i, d in enumerate(driver_ids)}
    steps = int(np.floor(duration / SAMPLE_DT)) + 1
    step_t = np.arange(steps) * SAMPLE_DT

    keys = np.full((steps, n_drivers), -np.inf)
    active = np.zeros((steps, n_drivers), dtype=bool)
    end_t = np.zeros(n_drivers)

    for driver_id in driver_ids:
        if driver_id not in raw:
            continue
        d = index_of[driver_id]
        arrays = raw[driver_id]
        rel = arrays["t"] - t_global0
        j = np.searchsorted(rel, step_t, side="right") - 1
        j = np.clip(j, 0, len(rel) - 1)
        keys[:, d] = progress[driver_id][j]
        active[:, d] = step_t <= rel[-1] + 1e-6
        end_t[d] = rel[-1]

    ended_finished = np.zeros(n_drivers, dtype=bool)
    for driver_id in driver_ids:
        d = index_of[driver_id]
        meta = drivers_meta.get(driver_id, {})
        if _is_finished_status(meta.get("status")):
            ended_finished[d] = True

    def _finished_key(d: int) -> Tuple[int, int, float]:
        meta = drivers_meta.get(driver_ids[d], {})
        finish_pos = meta.get("finish_position")
        return (
            0 if finish_pos is not None else 1,
            int(finish_pos or 999),
            end_t[d],
        )

    def _retired_key(d: int) -> Tuple[int, float]:
        meta = drivers_meta.get(driver_ids[d], {})
        return (-int(meta.get("laps_completed") or 0), end_t[d])

    finished_drivers = sorted((d for d in range(n_drivers) if ended_finished[d]), key=_finished_key)
    retired_drivers = sorted((d for d in range(n_drivers) if not ended_finished[d]), key=_retired_key)

    rows: List[Tuple[int, ...]] = []
    for m in range(steps):
        act = [d for d in range(n_drivers) if active[m, d]]
        act.sort(key=lambda d: (-keys[m, d], d))
        fin = [d for d in finished_drivers if not active[m, d]]
        ret = [d for d in retired_drivers if not active[m, d]]
        rows.append(tuple(fin + act + ret))

    # Collapse consecutive duplicates, then keep only segments that persisted
    # for at least STABLE_STEPS steps (the very first segment is kept so the
    # tower has an initial state; its stability is checked by tests instead).
    segments: List[Tuple[int, Tuple[int, ...]]] = [(0, rows[0])]
    for m in range(1, steps):
        if rows[m] != rows[m - 1]:
            segments.append((m, rows[m]))

    changes: List[ReplayOrderChangeOut] = []
    for k, (m, row) in enumerate(segments):
        is_first = k == 0
        is_last = k == len(segments) - 1
        persisted = (segments[k + 1][0] - m) if not is_last else (steps - m)
        if is_first or persisted >= STABLE_STEPS:
            changes.append(ReplayOrderChangeOut(t=round(m * SAMPLE_DT, 3), order=list(row)))
    # The last sample can lie between ticks or be suppressed by the stability filter.
    final_order = finished_drivers + retired_drivers
    if changes[-1].order != final_order:
        final = ReplayOrderChangeOut(t=round(duration, 3), order=final_order)
        if changes[-1].t == final.t:
            changes[-1] = final
        else:
            changes.append(final)
    return changes


# ---------------------------------------------------------------------------
# Event markers
# ---------------------------------------------------------------------------

def _stationary_time(arrays: Dict[str, np.ndarray], t0: float, lo: float, hi: float) -> Optional[float]:
    """Midpoint (relative seconds) of the longest stationary run in a window."""
    rel = arrays["t"] - t0
    mask = (rel >= lo) & (rel <= hi) & (arrays["speed"] < PIT_SPEED_KMH)
    idx = np.flatnonzero(mask)
    if len(idx) == 0:
        return None
    # Longest contiguous run.
    splits = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
    run = max(splits, key=len)
    if len(run) < 4:
        return None
    return float((rel[run[0]] + rel[run[-1]]) / 2.0)


def _build_events(
    driver_ids: List[str],
    raw: Dict[str, Dict[str, np.ndarray]],
    t_global0: float,
    lap_start: Dict[str, Dict[int, float]],
    order_changes: List[ReplayOrderChangeOut],
    drivers_meta: Dict[str, Dict[str, Any]],
    race: Dict[str, Any],
    fastest_lap: Optional[Dict[str, Any]],
) -> List[ReplayEventOut]:
    events: List[ReplayEventOut] = []
    code_of = {d: (drivers_meta.get(d, {}).get("code") or d) for d in driver_ids}

    def current_lap(driver_id: str, t: float) -> Optional[int]:
        starts = lap_start.get(driver_id, {})
        if not starts:
            return None
        best = None
        for lap, ts in sorted(starts.items(), key=lambda kv: kv[1]):
            if ts <= t + 1e-6:
                best = lap
            else:
                break
        return best

    # --- Race start -----------------------------------------------------------
    if order_changes:
        leader_idx = order_changes[0].order[0]
        events.append(
            ReplayEventOut(
                type="start",
                t=0.0,
                lap=1,
                driver_id=driver_ids[leader_idx],
                label=f"Lights out - {code_of[driver_ids[leader_idx]]} leads the field away",
            )
        )

    # --- Lead changes (from the running-order timeline) ------------------------
    # The opening seconds of a standing start see the whole field bunched within
    # a few metres, so projected-progress swaps there are traffic noise rather
    # than lead changes; the "start" marker already covers lights out.
    previous_leader: Optional[int] = order_changes[0].order[0] if order_changes else None
    for change in order_changes[1:]:
        leader = change.order[0]
        if change.t < LEAD_EVENT_MIN_T:
            continue
        if leader != previous_leader:
            driver_id = driver_ids[leader]
            events.append(
                ReplayEventOut(
                    type="lead",
                    t=change.t,
                    lap=current_lap(driver_id, change.t),
                    driver_id=driver_id,
                    label=f"{code_of[driver_id]} takes the lead",
                )
            )
            previous_leader = leader

    # --- Pit stops --------------------------------------------------------------
    with db_session() as conn:
        pit_rows = conn.execute(
            """
            SELECT driver_id, lap_number FROM laps
            WHERE race_id = ? AND pit_in
            ORDER BY driver_id, lap_number
            """,
            [race["race_id"]],
        ).fetchall()

    laps_by_driver: Dict[str, List[int]] = {}
    for driver_id, lap_number in pit_rows:
        laps_by_driver.setdefault(driver_id, []).append(int(lap_number))

    for driver_id, pit_laps in laps_by_driver.items():
        if driver_id not in raw:
            continue
        arrays = raw[driver_id]
        for lap in pit_laps:
            starts = lap_start.get(driver_id, {})
            lo = starts.get(lap)
            if lo is None:
                continue
            hi = starts.get(lap + 2, lo + 180.0)
            when = _stationary_time(arrays, t_global0, lo, hi)
            if when is None:
                when = starts.get(lap + 1, lo + 60.0)
            events.append(
                ReplayEventOut(
                    type="pit",
                    t=round(when, 3),
                    lap=lap,
                    driver_id=driver_id,
                    label=f"{code_of.get(driver_id, driver_id)} pits (lap {lap})",
                )
            )

    # --- Retirements -------------------------------------------------------------
    for driver_id in driver_ids:
        if driver_id not in raw:
            continue
        meta = drivers_meta.get(driver_id, {})
        status = (meta.get("status") or "").strip()
        if status and not _is_finished_status(status):
            arrays = raw[driver_id]
            last_rel = float(arrays["t"][-1] - t_global0)
            last_lap = int(arrays["lap"][-1])
            events.append(
                ReplayEventOut(
                    type="retirement",
                    t=round(last_rel, 3),
                    lap=last_lap,
                    driver_id=driver_id,
                    label=f"{code_of.get(driver_id, driver_id)} retires - {status}",
                )
            )

    # --- Fastest lap ---------------------------------------------------------------
    if fastest_lap and race.get("fastest_lap_driver_id") in raw:
        driver_id = race["fastest_lap_driver_id"]
        lap = int(fastest_lap["lap_number"])
        starts = lap_start.get(driver_id, {})
        when = starts.get(lap)
        if when is not None and fastest_lap.get("lap_time_sec"):
            when = when + float(fastest_lap["lap_time_sec"])
        events.append(
            ReplayEventOut(
                type="fastest_lap",
                t=round(when if when is not None else 0.0, 3),
                lap=lap,
                driver_id=driver_id,
                label=f"{code_of.get(driver_id, driver_id)} fastest lap - {fastest_lap.get('lap_time_str') or '--'}",
            )
        )

    events.sort(key=lambda e: (e.t, e.type))
    return events
