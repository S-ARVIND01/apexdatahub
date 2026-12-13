"""
Phase 7 - Driver and constructor profiles.

Aggregates the stored race results into season statistics, per-race rows and
(when several seasons exist) a career view. Every metric is defined explicitly -
see the Phase 7 block in ``f1_schemas`` and the README for the formulas.

Data notes
----------
* ``poles`` uses Grand Prix qualifying classification, with a race-grid fallback
  for rounds without a stored qualifying session.
* ``dnfs`` counts rows with no classification (``finish_position IS NULL``).
* Unclassified results never contribute to average finish or positions gained.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    ConstructorDriverContributionOut,
    ConstructorOut,
    ConstructorProfileOut,
    ConstructorRaceRowOut,
    ConstructorSeasonStatOut,
    ConstructorSummaryOut,
    DriverOut,
    DriverProfileOut,
    DriverRaceRowOut,
    DriverSeasonStatOut,
    DriverSummaryOut,
)
from backend.src.services._row_builders import col_map


# ---------------------------------------------------------------------------
# Shared row builders
# ---------------------------------------------------------------------------

_DRIVER_WITH_TEAM_SQL = """
    SELECT d.driver_id, d.driver_number, d.code, d.first_name, d.last_name,
           d.full_name, d.nationality, d.team_id,
           c.constructor_id, c.name,
           c.full_name  AS constructor_full_name,
           c.nationality AS constructor_nationality,
           c.color_hex, c.secondary_color_hex
    FROM drivers d
    LEFT JOIN constructors c ON d.team_id = c.constructor_id
    {where}
"""


def _build_driver(row: Dict[str, Any]) -> DriverOut:
    return DriverOut(
        driver_id=row["driver_id"],
        driver_number=row["driver_number"],
        code=row["code"] or "",
        first_name=row["first_name"] or "",
        last_name=row["last_name"] or "",
        full_name=row["full_name"] or "",
        nationality=row["nationality"] or "",
        team_id=row["team_id"],
    )


def _build_constructor(row: Dict[str, Any], prefix: str = "") -> Optional[ConstructorOut]:
    key = f"{prefix}constructor_id"
    if not row.get(key):
        return None
    return ConstructorOut(
        constructor_id=row[key],
        name=row.get(f"{prefix}name") or "",
        full_name=row.get(f"{prefix}constructor_full_name") or row.get(f"{prefix}name") or "",
        nationality=row.get(f"{prefix}constructor_nationality") or "",
        color_hex=row.get(f"{prefix}color_hex") or "#CCCCCC",
        secondary_color_hex=row.get(f"{prefix}secondary_color_hex"),
    )


def _fetch_driver_with_team(conn, driver_id: str) -> Optional[Tuple[DriverOut, Optional[ConstructorOut]]]:
    cursor = conn.execute(_DRIVER_WITH_TEAM_SQL.format(where="WHERE d.driver_id = ?"), [driver_id])
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    row = {name: raw[idx] for name, idx in columns.items()}
    return _build_driver(row), _build_constructor(row)


def _fetch_constructor(conn, constructor_id: str) -> Optional[ConstructorOut]:
    cursor = conn.execute(
        """
        SELECT constructor_id, name, full_name, nationality, color_hex, secondary_color_hex
        FROM constructors WHERE constructor_id = ?
        """,
        [constructor_id],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    row = {name: raw[idx] for name, idx in columns.items()}
    return ConstructorOut(**row)


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class ProfileService:
    """Driver and constructor profile queries (Phase 7)."""

    # -- driver listing -----------------------------------------------------
    @staticmethod
    def list_drivers(year: int) -> List[DriverSummaryOut]:
        with db_session() as conn:
            cursor = conn.execute(
                """
                SELECT d.driver_id, d.driver_number, d.code, d.first_name, d.last_name,
                       d.full_name, d.nationality, d.team_id,
                       c.constructor_id, c.name,
                       c.full_name  AS constructor_full_name,
                       c.nationality AS constructor_nationality,
                       c.color_hex, c.secondary_color_hex,
                       ds.position AS championship_position, ds.points, ds.wins, ds.podiums
                FROM driver_standings ds
                JOIN drivers d ON ds.driver_id = d.driver_id
                LEFT JOIN constructors c ON ds.constructor_id = c.constructor_id
                WHERE ds.season_year = ?
                ORDER BY ds.position ASC
                """,
                [year],
            )
            columns = col_map(cursor)
            return [
                DriverSummaryOut(
                    driver=_build_driver({k: raw[v] for k, v in columns.items()}),
                    constructor=_build_constructor({k: raw[v] for k, v in columns.items()}),
                    season_year=year,
                    championship_position=raw[columns["championship_position"]],
                    points=float(raw[columns["points"]]),
                    wins=int(raw[columns["wins"]]),
                    podiums=int(raw[columns["podiums"]]),
                )
                for raw in cursor.fetchall()
            ]

    # -- driver profile -----------------------------------------------------
    @staticmethod
    def get_driver_profile(driver_id: str, year: int | None = None) -> Optional[DriverProfileOut]:
        with db_session() as conn:
            identity = _fetch_driver_with_team(conn, driver_id)
            if identity is None:
                return None
            driver, constructor = identity
            seasons = _fetch_driver_seasons(conn, driver_id)
            races = _fetch_driver_races(conn, driver_id)
        return DriverProfileOut(
            driver=driver,
            constructor=constructor,
            seasons=[item for item in seasons if year is None or item.season_year == year],
            races=[item for item in races if year is None or item.season_year == year],
        )

    # -- constructor listing ------------------------------------------------
    @staticmethod
    def list_constructors(year: int) -> List[ConstructorSummaryOut]:
        with db_session() as conn:
            cursor = conn.execute(
                """
                SELECT c.constructor_id, c.name, c.full_name, c.nationality,
                       c.color_hex, c.secondary_color_hex,
                       cs.position AS championship_position, cs.points, cs.wins, cs.podiums
                FROM constructor_standings cs
                JOIN constructors c ON cs.constructor_id = c.constructor_id
                WHERE cs.season_year = ?
                ORDER BY cs.position ASC
                """,
                [year],
            )
            columns = col_map(cursor)
            out: List[ConstructorSummaryOut] = []
            for raw in cursor.fetchall():
                row = {name: raw[idx] for name, idx in columns.items()}
                out.append(
                    ConstructorSummaryOut(
                        constructor=ConstructorOut(
                            constructor_id=row["constructor_id"],
                            name=row["name"] or "",
                            full_name=row["full_name"] or "",
                            nationality=row["nationality"] or "",
                            color_hex=row["color_hex"] or "#CCCCCC",
                            secondary_color_hex=row["secondary_color_hex"],
                        ),
                        season_year=year,
                        championship_position=row["championship_position"],
                        points=float(row["points"]),
                        wins=int(row["wins"]),
                        podiums=int(row["podiums"]),
                    )
                )
            return out

    # -- constructor profile ------------------------------------------------
    @staticmethod
    def get_constructor_profile(constructor_id: str, year: int | None = None) -> Optional[ConstructorProfileOut]:
        with db_session() as conn:
            constructor = _fetch_constructor(conn, constructor_id)
            if constructor is None:
                return None
            seasons = _fetch_constructor_seasons(conn, constructor_id)
            drivers = _fetch_constructor_drivers(conn, constructor_id, year)
            races = _fetch_constructor_races(conn, constructor_id)
        return ConstructorProfileOut(
            constructor=constructor,
            seasons=[item for item in seasons if year is None or item.season_year == year],
            drivers=drivers,
            races=[item for item in races if year is None or item.season_year == year],
        )


# ---------------------------------------------------------------------------
# Aggregation helpers
# ---------------------------------------------------------------------------

def _fetch_driver_seasons(conn, driver_id: str) -> List[DriverSeasonStatOut]:
    cursor = conn.execute(
        """
        SELECT
            r.season_year,
            COUNT(*)                                                      AS races,
            SUM(CASE WHEN rr.finish_position = 1 THEN 1 ELSE 0 END)       AS wins,
            SUM(CASE WHEN rr.finish_position <= 3 THEN 1 ELSE 0 END)      AS podiums,
            COUNT(*) FILTER (WHERE qs.race_id IS NULL AND rr.grid_position = 1)
                + (SELECT COUNT(*) FROM qualifying_results q JOIN races qr USING (race_id)
                   WHERE q.driver_id = ? AND q.position = 1 AND qr.season_year = r.season_year) AS poles,
            SUM(CASE WHEN rr.fastest_lap_rank = 1 THEN 1 ELSE 0 END)      AS fastest_laps,
            SUM(CASE WHEN rr.finish_position IS NULL THEN 1 ELSE 0 END)   AS dnfs,
            SUM(rr.points)                                                AS points,
            MIN(rr.finish_position)                                       AS best_finish,
            AVG(rr.finish_position)                                       AS avg_finish,
            AVG(rr.grid_position)                                         AS avg_grid,
            SUM(rr.grid_position - rr.finish_position)                    AS positions_gained
        FROM race_results rr
        JOIN races r ON rr.race_id = r.race_id
        LEFT JOIN race_sessions qs ON qs.race_id = r.race_id AND qs.session_type = 'Q'
        WHERE rr.driver_id = ?
        GROUP BY r.season_year
        ORDER BY r.season_year ASC
        """,
        [driver_id, driver_id],
    )
    columns = col_map(cursor)
    rows = cursor.fetchall()

    positions: Dict[int, Optional[int]] = {}
    standing_points: Dict[int, Optional[float]] = {}
    for row in rows:
        year = row[columns["season_year"]]
        standing = conn.execute(
            "SELECT position, points FROM driver_standings WHERE season_year = ? AND driver_id = ?",
            [year, driver_id],
        ).fetchone()
        positions[year] = standing[0] if standing else None
        standing_points[year] = float(standing[1]) if standing else None

    out: List[DriverSeasonStatOut] = []
    for raw in rows:
        row = {name: raw[idx] for name, idx in columns.items()}
        races = int(row["races"])
        dnfs = int(row["dnfs"] or 0)
        out.append(
            DriverSeasonStatOut(
                season_year=int(row["season_year"]),
                races=races,
                wins=int(row["wins"] or 0),
                podiums=int(row["podiums"] or 0),
                poles=int(row["poles"] or 0),
                fastest_laps=int(row["fastest_laps"] or 0),
                dnfs=dnfs,
                points=round(float(row["points"] or 0.0), 1),
                standings_points=standing_points.get(int(row["season_year"])),
                championship_position=positions.get(int(row["season_year"])),
                best_finish=int(row["best_finish"]) if row["best_finish"] is not None else None,
                avg_finish=round(float(row["avg_finish"]), 2) if row["avg_finish"] is not None else None,
                avg_grid=round(float(row["avg_grid"]), 2) if row["avg_grid"] is not None else None,
                positions_gained=int(row["positions_gained"] or 0),
                finish_rate=round((races - dnfs) / races * 100, 1) if races else 0.0,
            )
        )
    return out


def _fetch_driver_races(conn, driver_id: str) -> List[DriverRaceRowOut]:
    cursor = conn.execute(
        """
        SELECT r.race_id, r.season_year, r.round_number, r.race_name,
               ci.circuit_name,
               rr.constructor_id, c.color_hex AS team_color,
               rr.grid_position, q.position AS qualifying_position, rr.finish_position, rr.position_text,
               rr.status, rr.points, rr.laps_completed, rr.fastest_lap_rank
        FROM race_results rr
        JOIN races r        ON rr.race_id = r.race_id
        LEFT JOIN circuits  ci ON r.circuit_id = ci.circuit_id
        LEFT JOIN constructors c ON rr.constructor_id = c.constructor_id
        LEFT JOIN qualifying_results q ON q.race_id = r.race_id AND q.driver_id = rr.driver_id
        WHERE rr.driver_id = ?
        ORDER BY r.season_year ASC, r.round_number ASC
        """,
        [driver_id],
    )
    columns = col_map(cursor)
    out: List[DriverRaceRowOut] = []
    for raw in cursor.fetchall():
        row = {name: raw[idx] for name, idx in columns.items()}
        finish = row["finish_position"]
        grid = int(row["grid_position"] or 0)
        out.append(
            DriverRaceRowOut(
                race_id=row["race_id"],
                season_year=int(row["season_year"]),
                round_number=int(row["round_number"]),
                race_name=row["race_name"],
                circuit_name=row["circuit_name"],
                constructor_id=row["constructor_id"],
                team_color=row["team_color"] or "#CCCCCC",
                grid_position=grid,
                qualifying_position=row["qualifying_position"],
                finish_position=int(finish) if finish is not None else None,
                position_text=row["position_text"] or "",
                status=row["status"] or "",
                points=round(float(row["points"] or 0.0), 1),
                laps_completed=int(row["laps_completed"] or 0),
                positions_gained=(grid - int(finish)) if finish is not None else 0,
                fastest_lap_rank=int(row["fastest_lap_rank"]) if row["fastest_lap_rank"] is not None else None,
                is_dnf=finish is None,
            )
        )
    return out


def _fetch_constructor_seasons(conn, constructor_id: str) -> List[ConstructorSeasonStatOut]:
    cursor = conn.execute(
        """
        SELECT
            r.season_year,
            COUNT(DISTINCT r.race_id)                                     AS races,
            SUM(CASE WHEN rr.finish_position = 1 THEN 1 ELSE 0 END)       AS wins,
            SUM(CASE WHEN rr.finish_position <= 3 THEN 1 ELSE 0 END)      AS podiums,
            COUNT(*) FILTER (WHERE qs.race_id IS NULL AND rr.grid_position = 1)
                + (SELECT COUNT(*) FROM qualifying_results q JOIN races qr USING (race_id)
                   WHERE q.constructor_id = ? AND q.position = 1 AND qr.season_year = r.season_year) AS poles,
            SUM(CASE WHEN rr.fastest_lap_rank = 1 THEN 1 ELSE 0 END)      AS fastest_laps,
            SUM(CASE WHEN rr.finish_position IS NULL THEN 1 ELSE 0 END)   AS dnfs,
            SUM(rr.points)                                                AS points
        FROM race_results rr
        JOIN races r ON rr.race_id = r.race_id
        LEFT JOIN race_sessions qs ON qs.race_id = r.race_id AND qs.session_type = 'Q'
        WHERE rr.constructor_id = ?
        GROUP BY r.season_year
        ORDER BY r.season_year ASC
        """,
        [constructor_id, constructor_id],
    )
    columns = col_map(cursor)
    rows = cursor.fetchall()

    positions: Dict[int, Optional[int]] = {}
    standing_points: Dict[int, Optional[float]] = {}
    for raw in rows:
        year = int(raw[columns["season_year"]])
        standing = conn.execute(
            "SELECT position, points FROM constructor_standings WHERE season_year = ? AND constructor_id = ?",
            [year, constructor_id],
        ).fetchone()
        positions[year] = standing[0] if standing else None
        standing_points[year] = float(standing[1]) if standing else None

    out: List[ConstructorSeasonStatOut] = []
    for raw in rows:
        row = {name: raw[idx] for name, idx in columns.items()}
        year = int(row["season_year"])
        out.append(
            ConstructorSeasonStatOut(
                season_year=year,
                races=int(row["races"]),
                wins=int(row["wins"] or 0),
                podiums=int(row["podiums"] or 0),
                poles=int(row["poles"] or 0),
                fastest_laps=int(row["fastest_laps"] or 0),
                dnfs=int(row["dnfs"] or 0),
                points=round(float(row["points"] or 0.0), 1),
                standings_points=standing_points.get(year),
                championship_position=positions.get(year),
            )
        )
    return out


def _fetch_constructor_drivers(conn, constructor_id: str, year: int | None) -> List[ConstructorDriverContributionOut]:
    cursor = conn.execute(
        """
        SELECT d.driver_id, d.driver_number, d.code, d.first_name, d.last_name,
               d.full_name, d.nationality, d.team_id,
               SUM(rr.points)                                                AS points,
               SUM(CASE WHEN rr.finish_position = 1 THEN 1 ELSE 0 END)       AS wins,
               SUM(CASE WHEN rr.finish_position <= 3 THEN 1 ELSE 0 END)      AS podiums
        FROM race_results rr
        JOIN drivers d ON rr.driver_id = d.driver_id
        JOIN races r ON rr.race_id = r.race_id
        WHERE rr.constructor_id = ? AND (? IS NULL OR r.season_year = ?)
        GROUP BY d.driver_id, d.driver_number, d.code, d.first_name, d.last_name,
                 d.full_name, d.nationality, d.team_id
        ORDER BY points DESC
        """,
        [constructor_id, year, year],
    )
    columns = col_map(cursor)
    rows = [{name: raw[idx] for name, idx in columns.items()} for raw in cursor.fetchall()]
    total = sum(float(row["points"] or 0.0) for row in rows) or 1.0

    return [
        ConstructorDriverContributionOut(
            driver=_build_driver(row),
            points=round(float(row["points"] or 0.0), 1),
            wins=int(row["wins"] or 0),
            podiums=int(row["podiums"] or 0),
            share_pct=round(float(row["points"] or 0.0) / total * 100, 1),
        )
        for row in rows
    ]


def _fetch_constructor_races(conn, constructor_id: str) -> List[ConstructorRaceRowOut]:
    cursor = conn.execute(
        """
        SELECT r.race_id, r.season_year, r.round_number, r.race_name,
               SUM(rr.points)                                                AS points,
               MIN(rr.finish_position)                                       AS best_finish,
               SUM(CASE WHEN rr.finish_position IS NULL THEN 1 ELSE 0 END)   AS dnfs,
               MAX(CASE WHEN rr.fastest_lap_rank = 1 THEN 1 ELSE 0 END)      AS fastest_lap
        FROM race_results rr
        JOIN races r ON rr.race_id = r.race_id
        WHERE rr.constructor_id = ?
        GROUP BY r.race_id, r.season_year, r.round_number, r.race_name
        ORDER BY r.season_year ASC, r.round_number ASC
        """,
        [constructor_id],
    )
    columns = col_map(cursor)
    out: List[ConstructorRaceRowOut] = []
    for raw in cursor.fetchall():
        row = {name: raw[idx] for name, idx in columns.items()}
        out.append(
            ConstructorRaceRowOut(
                race_id=row["race_id"],
                season_year=int(row["season_year"]),
                round_number=int(row["round_number"]),
                race_name=row["race_name"],
                points=round(float(row["points"] or 0.0), 1),
                best_finish=int(row["best_finish"]) if row["best_finish"] is not None else None,
                dnfs=int(row["dnfs"] or 0),
                fastest_lap=bool(row["fastest_lap"] or 0),
            )
        )
    return out
