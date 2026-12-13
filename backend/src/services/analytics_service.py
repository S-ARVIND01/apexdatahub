"""
Analytics service - season-level aggregated insights.

  get_points_progression(year)  -> cumulative driver + constructor points per round
  get_season_fastest_laps(year) -> fastest lap winner per race in the season
"""
from typing import List, Optional

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    ConstructorOut,
    DriverOut,
    PointsProgressionEntryOut,
    PointsProgressionOut,
    SeasonFastestLapOut,
)
from backend.src.services._row_builders import col_map


_TOP_N_DRIVERS = 8
_TOP_N_CONSTRUCTORS = 5


class AnalyticsService:

    @staticmethod
    def get_points_progression(year: int) -> Optional[PointsProgressionOut]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM seasons WHERE year = ?", [year]
            ).fetchone()
            if not exists:
                return None

            cursor = conn.execute(
                """
                SELECT
                    r.round_number,
                    r.race_id,
                    r.race_name,
                    r.race_date,
                    rr.driver_id,
                    d.code,
                    d.first_name,
                    d.last_name,
                    d.full_name,
                    d.nationality,
                    d.team_id,
                    c.constructor_id,
                    c.color_hex,
                    SUM(rr.points) OVER (
                        PARTITION BY rr.driver_id
                        ORDER BY r.round_number
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) AS cumulative_points
                FROM race_results rr
                JOIN races       r ON rr.race_id = r.race_id
                JOIN drivers     d ON rr.driver_id = d.driver_id
                JOIN constructors c ON rr.constructor_id = c.constructor_id
                WHERE r.season_year = ?
                ORDER BY rr.driver_id, r.round_number
                """,
                [year],
            )
            cols = col_map(cursor)
            rows = cursor.fetchall()

            last_points: dict = {}
            for raw in rows:
                did = raw[cols["driver_id"]]
                last_points[did] = raw[cols["cumulative_points"]]
            top_drivers = sorted(last_points, key=lambda d: last_points[d], reverse=True)[:_TOP_N_DRIVERS]

            driver_series: dict = {d: [] for d in top_drivers}
            for raw in rows:
                did = raw[cols["driver_id"]]
                if did not in top_drivers:
                    continue
                driver_series[did].append(
                    PointsProgressionEntryOut(
                        round_number=raw[cols["round_number"]],
                        race_name=raw[cols["race_name"]],
                        race_date=raw[cols["race_date"]],
                        driver_id=did,
                        driver_code=raw[cols["code"]],
                        cumulative_points=raw[cols["cumulative_points"]],
                        team_color=raw[cols["color_hex"]] or "#64748B",
                    )
                )

            cursor2 = conn.execute(
                """
                SELECT
                    r.round_number,
                    r.race_name,
                    r.race_date,
                    rr.constructor_id,
                    c.name,
                    c.color_hex,
                    SUM(rr.points) OVER (
                        PARTITION BY rr.constructor_id
                        ORDER BY r.round_number
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) AS cumulative_points
                FROM race_results rr
                JOIN races        r ON rr.race_id = r.race_id
                JOIN constructors c ON rr.constructor_id = c.constructor_id
                WHERE r.season_year = ?
                ORDER BY rr.constructor_id, r.round_number
                """,
                [year],
            )
            cols2 = col_map(cursor2)
            rows2 = cursor2.fetchall()

            last_c_points: dict = {}
            for raw in rows2:
                cid = raw[cols2["constructor_id"]]
                last_c_points[cid] = raw[cols2["cumulative_points"]]
            top_constructors = sorted(
                last_c_points, key=lambda c: last_c_points[c], reverse=True
            )[:_TOP_N_CONSTRUCTORS]

            constructor_series: dict = {c: [] for c in top_constructors}
            for raw in rows2:
                cid = raw[cols2["constructor_id"]]
                if cid not in top_constructors:
                    continue
                constructor_series[cid].append(
                    PointsProgressionEntryOut(
                        round_number=raw[cols2["round_number"]],
                        race_name=raw[cols2["race_name"]],
                        race_date=raw[cols2["race_date"]],
                        constructor_id=cid,
                        cumulative_points=raw[cols2["cumulative_points"]],
                        team_color=raw[cols2["color_hex"]] or "#64748B",
                    )
                )

            return PointsProgressionOut(
                season_year=year,
                drivers=[driver_series[d] for d in top_drivers],
                constructors=[constructor_series[c] for c in top_constructors],
            )

    @staticmethod
    def get_season_fastest_laps(year: int) -> Optional[List[SeasonFastestLapOut]]:
        with db_session() as conn:
            exists = conn.execute(
                "SELECT 1 FROM seasons WHERE year = ?", [year]
            ).fetchone()
            if not exists:
                return None

            cursor = conn.execute(
                """
                SELECT
                    r.race_id,
                    r.round_number,
                    r.race_name,
                    rr.driver_id,
                    d.driver_number,
                    d.code,
                    d.first_name,
                    d.last_name,
                    d.full_name,
                    d.nationality,
                    d.team_id,
                    c.constructor_id,
                    c.name            AS constructor_name,
                    c.full_name       AS constructor_full_name,
                    c.nationality     AS constructor_nationality,
                    c.color_hex,
                    c.secondary_color_hex,
                    rr.fastest_lap_time,
                    rr.fastest_lap_speed
                FROM race_results rr
                JOIN races        r ON rr.race_id = r.race_id
                JOIN drivers      d ON rr.driver_id = d.driver_id
                JOIN constructors c ON rr.constructor_id = c.constructor_id
                WHERE r.season_year = ?
                  AND rr.fastest_lap_rank = 1
                  AND rr.fastest_lap_time IS NOT NULL
                ORDER BY r.round_number
                """,
                [year],
            )
            cols = col_map(cursor)
            rows = cursor.fetchall()
            if not rows:
                return []

            results = []
            for raw in rows:
                driver = DriverOut(
                    driver_id=raw[cols["driver_id"]],
                    driver_number=raw[cols["driver_number"]],
                    code=raw[cols["code"]] or "",
                    first_name=raw[cols["first_name"]] or "",
                    last_name=raw[cols["last_name"]] or "",
                    full_name=raw[cols["full_name"]] or "",
                    nationality=raw[cols["nationality"]] or "",
                    team_id=raw[cols["team_id"]],
                )
                constructor = ConstructorOut(
                    constructor_id=raw[cols["constructor_id"]],
                    name=raw[cols["constructor_name"]] or "",
                    full_name=raw[cols["constructor_full_name"]] or "",
                    nationality=raw[cols["constructor_nationality"]] or "",
                    color_hex=raw[cols["color_hex"]] or "#CCCCCC",
                    secondary_color_hex=raw[cols["secondary_color_hex"]],
                )
                results.append(
                    SeasonFastestLapOut(
                        race_id=raw[cols["race_id"]],
                        round_number=raw[cols["round_number"]],
                        race_name=raw[cols["race_name"]],
                        driver=driver,
                        constructor=constructor,
                        fastest_lap_time=raw[cols["fastest_lap_time"]],
                        fastest_lap_speed=raw[cols["fastest_lap_speed"]],
                    )
                )
            return results
