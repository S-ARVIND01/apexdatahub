"""Race detail data access — overview, results, stints, pit-stops, weather."""
from typing import Dict, List, Optional

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    ConstructorOut,
    DriverComparisonOut,
    DriverComparisonStatOut,
    DriverOut,
    LapChartEntryOut,
    LapChartOut,
    PitStopOut,
    RaceOverviewOut,
    RaceResultOut,
    RaceStintOut,
    TyreUsageOut,
    TyreUsageSummaryOut,
    WeatherOut,
)
from backend.src.services._row_builders import (
    build_race_summary,
    col_map,
)
from backend.src.services.season_service import _RACE_SUMMARY_QUERY


class RaceService:
    @staticmethod
    def get_race_overview(race_id: str) -> Optional[RaceOverviewOut]:
        with db_session() as conn:
            race_summary = _fetch_race_summary(conn, race_id)
            if race_summary is None:
                return None

            results = _fetch_results(conn, race_id)
            podium = [r for r in results if r.finish_position in (1, 2, 3)]

            return RaceOverviewOut(
                race=race_summary,
                podium=podium,
                results=results,
                stints=_fetch_stints(conn, race_id),
                pit_stops=_fetch_pit_stops(conn, race_id),
                weather=_fetch_weather(conn, race_id),
            )

    @staticmethod
    def get_race_results(race_id: str) -> Optional[List[RaceResultOut]]:
        with db_session() as conn:
            # Lightweight check — avoid loading the full overview just for results.
            exists = conn.execute(
                "SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if not exists:
                return None
            return _fetch_results(conn, race_id)

    @staticmethod
    def get_race_stints(race_id: str) -> Optional[List[RaceStintOut]]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if not exists:
                return None
            return _fetch_stints(conn, race_id)

    @staticmethod
    def get_race_pit_stops(race_id: str) -> Optional[List[PitStopOut]]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if not exists:
                return None
            return _fetch_pit_stops(conn, race_id)

    @staticmethod
    def get_lap_chart(race_id: str) -> Optional[LapChartOut]:
        """Synthesize a lap-by-lap position chart from stint/result data."""
        with db_session() as conn:
            race_row = conn.execute(
                "SELECT laps_total FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if race_row is None:
                return None
            total_laps: int = race_row[0]

            results = _fetch_results(conn, race_id)
            if not results:
                return LapChartOut(race_id=race_id, total_laps=total_laps, entries=[])

            stints = _fetch_stints(conn, race_id)
            pit_stops = _fetch_pit_stops(conn, race_id)

            entries = _synthesize_lap_chart(results, stints, pit_stops, total_laps)
            return LapChartOut(race_id=race_id, total_laps=total_laps, entries=entries)

    @staticmethod
    def get_tyre_usage(race_id: str) -> Optional[TyreUsageOut]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if not exists:
                return None
            return _compute_tyre_usage(conn, race_id)

    @staticmethod
    def get_driver_comparison(
        race_id: str, driver_a_id: str, driver_b_id: str
    ) -> Optional[DriverComparisonOut]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            if not exists:
                return None

            results = {r.driver.driver_id: r for r in _fetch_results(conn, race_id)}
            if driver_a_id not in results or driver_b_id not in results:
                return None

            stints_all = _fetch_stints(conn, race_id)
            pits_all = _fetch_pit_stops(conn, race_id)

            def _build_stat(driver_id: str) -> DriverComparisonStatOut:
                r = results[driver_id]
                return DriverComparisonStatOut(
                    driver=r.driver,
                    constructor=r.constructor,
                    grid_position=r.grid_position,
                    finish_position=r.finish_position,
                    position_text=r.position_text,
                    points=r.points,
                    laps_completed=r.laps_completed,
                    fastest_lap_time=r.fastest_lap_time,
                    fastest_lap_speed=r.fastest_lap_speed,
                    fastest_lap_rank=r.fastest_lap_rank,
                    pit_stops_count=r.pit_stops_count,
                    stints=[s for s in stints_all if s.driver_id == driver_id],
                    pit_stops=[p for p in pits_all if p.driver_id == driver_id],
                )

            return DriverComparisonOut(
                race_id=race_id,
                driver_a=_build_stat(driver_a_id),
                driver_b=_build_stat(driver_b_id),
            )


# ---------------------------------------------------------------------------
# Private helpers — one focused function per entity type
# ---------------------------------------------------------------------------

def _fetch_race_summary(conn, race_id: str):
    query = _RACE_SUMMARY_QUERY + "WHERE r.race_id = ?"
    cursor = conn.execute(query, [race_id])
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return build_race_summary({k: raw[v] for k, v in columns.items()})


def _fetch_results(conn, race_id: str) -> List[RaceResultOut]:
    cursor = conn.execute(
        """
        SELECT
            rr.result_id,
            rr.race_id,
            rr.grid_position,
            rr.finish_position,
            rr.position_text,
            rr.points,
            rr.laps_completed,
            rr.status,
            rr.time_millis,
            rr.time_string,
            rr.gap_to_leader,
            rr.interval_gap,
            rr.fastest_lap_rank,
            rr.fastest_lap_time,
            rr.fastest_lap_speed,
            rr.pit_stops_count,

            d.driver_id,
            d.driver_number,
            d.code,
            d.first_name,
            d.last_name,
            d.full_name,
            d.nationality,
            d.team_id,

            c.constructor_id,
            c.name,
            c.full_name        AS constructor_full_name,
            c.nationality      AS constructor_nationality,
            c.color_hex,
            c.secondary_color_hex

        FROM race_results rr
        JOIN drivers      d ON rr.driver_id      = d.driver_id
        JOIN constructors c ON rr.constructor_id = c.constructor_id
        WHERE rr.race_id = ?
        ORDER BY CASE WHEN rr.finish_position IS NULL THEN 999
                      ELSE rr.finish_position END ASC
        """,
        [race_id],
    )
    columns = col_map(cursor)
    results: List[RaceResultOut] = []

    for raw in cursor.fetchall():
        row = {k: raw[v] for k, v in columns.items()}
        finish_pos = row["finish_position"]
        grid_pos = row["grid_position"]
        delta = (grid_pos - finish_pos) if finish_pos is not None else 0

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
            constructor_id=row["constructor_id"],
            name=row["name"] or "",
            full_name=row["constructor_full_name"] or "",
            nationality=row["constructor_nationality"] or "",
            color_hex=row["color_hex"] or "#CCCCCC",
            secondary_color_hex=row["secondary_color_hex"],
        )
        results.append(
            RaceResultOut(
                result_id=row["result_id"],
                race_id=row["race_id"],
                grid_position=grid_pos,
                finish_position=finish_pos,
                position_text=row["position_text"],
                position_delta=delta,
                points=float(row["points"]),
                laps_completed=row["laps_completed"],
                status=row["status"],
                time_millis=row["time_millis"],
                time_string=row["time_string"],
                gap_to_leader=row["gap_to_leader"],
                interval_gap=row["interval_gap"],
                fastest_lap_rank=row["fastest_lap_rank"],
                fastest_lap_time=row["fastest_lap_time"],
                fastest_lap_speed=row["fastest_lap_speed"],
                pit_stops_count=row["pit_stops_count"] or 0,
                driver=driver,
                constructor=constructor,
            )
        )
    return results


def _fetch_stints(conn, race_id: str) -> List[RaceStintOut]:
    cursor = conn.execute(
        """
        SELECT
            rs.stint_id,
            rs.race_id,
            rs.driver_id,
            d.code          AS driver_code,
            d.full_name     AS driver_name,
            c.constructor_id,
            c.color_hex     AS team_color,
            rs.stint_number,
            rs.compound,
            rs.start_lap,
            rs.end_lap,
            rs.total_laps,
            rs.tyre_age_at_start
        FROM race_stints rs
        JOIN drivers      d ON rs.driver_id = d.driver_id
        JOIN constructors c ON d.team_id    = c.constructor_id
        WHERE rs.race_id = ?
        ORDER BY d.code ASC, rs.stint_number ASC
        """,
        [race_id],
    )
    columns = col_map(cursor)
    return [
        RaceStintOut(
            stint_id=raw[columns["stint_id"]],
            race_id=raw[columns["race_id"]],
            driver_id=raw[columns["driver_id"]],
            driver_code=raw[columns["driver_code"]] or "",
            driver_name=raw[columns["driver_name"]] or "",
            constructor_id=raw[columns["constructor_id"]],
            team_color=raw[columns["team_color"]] or "#CCCCCC",
            stint_number=raw[columns["stint_number"]],
            compound=raw[columns["compound"]],
            start_lap=raw[columns["start_lap"]],
            end_lap=raw[columns["end_lap"]],
            total_laps=raw[columns["total_laps"]],
            tyre_age_at_start=raw[columns["tyre_age_at_start"]] or 0,
        )
        for raw in cursor.fetchall()
    ]


def _fetch_pit_stops(conn, race_id: str) -> List[PitStopOut]:
    cursor = conn.execute(
        """
        SELECT
            ps.pit_stop_id,
            ps.race_id,
            ps.driver_id,
            d.code          AS driver_code,
            d.full_name     AS driver_name,
            c.constructor_id,
            c.color_hex     AS team_color,
            ps.stop_number,
            ps.lap,
            ps.pit_time_duration_sec,
            ps.stop_duration_sec,
            ps.stint_compound_before,
            ps.stint_compound_after
        FROM pit_stops ps
        JOIN drivers      d ON ps.driver_id = d.driver_id
        JOIN constructors c ON d.team_id    = c.constructor_id
        WHERE ps.race_id = ?
        ORDER BY ps.lap ASC, ps.stop_number ASC
        """,
        [race_id],
    )
    columns = col_map(cursor)
    return [
        PitStopOut(
            pit_stop_id=raw[columns["pit_stop_id"]],
            race_id=raw[columns["race_id"]],
            driver_id=raw[columns["driver_id"]],
            driver_code=raw[columns["driver_code"]] or "",
            driver_name=raw[columns["driver_name"]] or "",
            constructor_id=raw[columns["constructor_id"]],
            team_color=raw[columns["team_color"]] or "#CCCCCC",
            stop_number=raw[columns["stop_number"]],
            lap=raw[columns["lap"]],
            pit_time_duration_sec=raw[columns["pit_time_duration_sec"]],
            stop_duration_sec=raw[columns["stop_duration_sec"]],
            stint_compound_before=raw[columns["stint_compound_before"]],
            stint_compound_after=raw[columns["stint_compound_after"]],
        )
        for raw in cursor.fetchall()
    ]


def _fetch_weather(conn, race_id: str) -> Optional[WeatherOut]:
    cursor = conn.execute(
        """
        SELECT
            record_id, race_id, session_type,
            air_temp_celsius, track_temp_celsius,
            humidity_percent, pressure_mbar,
            wind_speed_ms, wind_direction_deg, rainfall
        FROM weather_records
        WHERE race_id = ?
        LIMIT 1
        """,
        [race_id],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return WeatherOut(
        record_id=raw[columns["record_id"]],
        race_id=raw[columns["race_id"]],
        session_type=raw[columns["session_type"]],
        air_temp_celsius=raw[columns["air_temp_celsius"]],
        track_temp_celsius=raw[columns["track_temp_celsius"]],
        humidity_percent=raw[columns["humidity_percent"]],
        pressure_mbar=raw[columns["pressure_mbar"]],
        wind_speed_ms=raw[columns["wind_speed_ms"]],
        wind_direction_deg=raw[columns["wind_direction_deg"]],
        rainfall=bool(raw[columns["rainfall"]]),
    )


# ---------------------------------------------------------------------------
# Phase 4 helpers — lap chart synthesis & tyre usage
# ---------------------------------------------------------------------------

def _synthesize_lap_chart(
    results: List[RaceResultOut],
    stints: List[RaceStintOut],
    pit_stops: List[PitStopOut],
    total_laps: int,
) -> List[LapChartEntryOut]:
    """
    Synthesize lap-by-lap positions from grid + pit stop + finish data.

    Algorithm per driver:
    1. Start at grid_position on lap 0.
    2. Build a sorted list of waypoints: (lap, target_position).
       - Lap 0 → grid position
       - Each pit stop lap → driver drops ~5 positions temporarily
       - Final lap → finish_position (or last known position for DNF)
    3. Linearly interpolate position between consecutive waypoints.
    4. At each lap, rank all drivers by their interpolated position to
       produce integer positions 1…N.
    """
    if not results:
        return []

    # Build per-driver waypoints
    pit_laps_by_driver: Dict[str, List[int]] = {}
    for ps in pit_stops:
        pit_laps_by_driver.setdefault(ps.driver_id, []).append(ps.lap)

    # Track how many active drivers finish (used for DNF position estimate)
    finishers = sorted(
        [r for r in results if r.finish_position is not None],
        key=lambda r: r.finish_position,  # type: ignore[arg-type]
    )
    dnf_position = len(finishers) + 1

    def _waypoints(r: RaceResultOut) -> List[tuple]:
        """Return sorted list of (lap, float_position) waypoints."""
        grid = float(r.grid_position)
        finish = float(r.finish_position) if r.finish_position else float(dnf_position)
        driver_pits = sorted(pit_laps_by_driver.get(r.driver.driver_id, []))

        pts: List[tuple] = [(0, grid)]
        prev_pos = grid

        for pit_lap in driver_pits:
            # Approach position smoothly just before the pit
            approach_pos = prev_pos + (finish - prev_pos) * (pit_lap / total_laps)
            pts.append((max(0, pit_lap - 1), approach_pos))
            # Immediately after pit: driver drops a few places in the pit window
            post_pit_pos = min(approach_pos + 5.0, len(results))
            pts.append((pit_lap, post_pit_pos))
            prev_pos = post_pit_pos

        pts.append((total_laps, finish))
        return pts

    # Compute float position per driver per lap
    float_positions: Dict[str, Dict[int, float]] = {}
    for r in results:
        wpts = _waypoints(r)
        driver_id = r.driver.driver_id
        float_positions[driver_id] = {}

        for lap in range(0, total_laps + 1):
            # Find surrounding waypoints
            before = wpts[0]
            after = wpts[-1]
            for i in range(len(wpts) - 1):
                if wpts[i][0] <= lap <= wpts[i + 1][0]:
                    before, after = wpts[i], wpts[i + 1]
                    break
            # Interpolate
            span = after[0] - before[0]
            if span == 0:
                pos = before[1]
            else:
                t = (lap - before[0]) / span
                pos = before[1] + t * (after[1] - before[1])
            float_positions[driver_id][lap] = pos

    # Build result_map for metadata lookup
    result_map = {r.driver.driver_id: r for r in results}

    entries: List[LapChartEntryOut] = []
    for lap in range(0, total_laps + 1):
        # Rank all drivers by their float position on this lap
        ranked = sorted(results, key=lambda r: float_positions[r.driver.driver_id][lap])
        for rank, r in enumerate(ranked, start=1):
            entries.append(
                LapChartEntryOut(
                    lap=lap,
                    driver_code=r.driver.code,
                    driver_name=r.driver.full_name,
                    position=rank,
                    team_color=r.constructor.color_hex,
                    constructor_id=r.constructor.constructor_id,
                )
            )

    return entries


def _compute_tyre_usage(conn, race_id: str) -> TyreUsageOut:
    cursor = conn.execute(
        """
        SELECT rs.compound,
               COUNT(*)         AS total_stints,
               SUM(rs.total_laps) AS total_laps,
               COUNT(DISTINCT rs.driver_id) AS drivers_count
        FROM race_stints rs
        WHERE rs.race_id = ?
        GROUP BY rs.compound
        ORDER BY total_laps DESC
        """,
        [race_id],
    )
    columns = col_map(cursor)
    rows = cursor.fetchall()

    grand_total = sum(raw[columns["total_laps"]] for raw in rows) or 1
    compounds = [
        TyreUsageSummaryOut(
            compound=raw[columns["compound"]],
            total_stints=raw[columns["total_stints"]],
            total_laps=raw[columns["total_laps"]],
            drivers_count=raw[columns["drivers_count"]],
            pct_of_race=round(raw[columns["total_laps"]] / grand_total * 100, 1),
        )
        for raw in rows
    ]
    return TyreUsageOut(
        race_id=race_id,
        total_driver_laps=grand_total,
        compounds=compounds,
    )

