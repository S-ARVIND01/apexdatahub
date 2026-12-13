"""Season and calendar data access."""
from typing import List

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import RaceSummaryOut, SeasonOut
from backend.src.services._row_builders import build_race_summary, col_map

# ---------------------------------------------------------------------------
# Canonical JOIN query for race summary rows.
# Column aliases match the prefix conventions expected by build_race_summary().
# ---------------------------------------------------------------------------
_RACE_SUMMARY_QUERY = """
    SELECT
        r.race_id,
        r.season_year,
        r.round_number,
        r.race_name,
        r.race_date,
        r.laps_total,
        r.fastest_lap_time,
        r.pole_lap_time,
        r.weather_summary,
        r.status,

        c.circuit_id,
        c.circuit_name,
        c.country,
        c.city,
        c.length_km,
        c.corners,
        c.drs_zones,
        c.lap_record_time,
        c.lap_record_driver,
        c.lap_record_year,

        w_d.driver_id     AS winner_driver_id,
        w_d.driver_number AS winner_driver_number,
        w_d.code          AS winner_code,
        w_d.first_name    AS winner_first_name,
        w_d.last_name     AS winner_last_name,
        w_d.full_name     AS winner_full_name,
        w_d.nationality   AS winner_nationality,
        w_d.team_id       AS winner_team_id,

        w_c.constructor_id    AS wteam_constructor_id,
        w_c.name              AS wteam_name,
        w_c.full_name         AS wteam_full_name,
        w_c.nationality       AS wteam_nationality,
        w_c.color_hex         AS wteam_color_hex,
        w_c.secondary_color_hex AS wteam_secondary_color_hex,

        fl_d.driver_id   AS fl_driver_id,
        fl_d.code        AS fl_code,
        fl_d.first_name  AS fl_first_name,
        fl_d.last_name   AS fl_last_name,
        fl_d.full_name   AS fl_full_name,
        fl_d.nationality AS fl_nationality,

        p_d.driver_id   AS pole_driver_id,
        p_d.code        AS pole_code,
        p_d.first_name  AS pole_first_name,
        p_d.last_name   AS pole_last_name,
        p_d.full_name   AS pole_full_name,
        p_d.nationality AS pole_nationality

    FROM races r
    LEFT JOIN circuits    c   ON r.circuit_id           = c.circuit_id
    LEFT JOIN drivers     w_d ON r.winner_driver_id      = w_d.driver_id
    LEFT JOIN constructors w_c ON r.winner_constructor_id = w_c.constructor_id
    LEFT JOIN drivers     fl_d ON r.fastest_lap_driver_id = fl_d.driver_id
    LEFT JOIN drivers     p_d  ON r.pole_driver_id        = p_d.driver_id
"""


class SeasonService:
    @staticmethod
    def get_seasons() -> List[SeasonOut]:
        """
        List the seasons that actually have race data.

        Seasons with zero races are excluded so the API never advertises a
        season the dashboard cannot render (selecting one previously produced a
        404 from the calendar endpoint and surfaced an error banner).
        """
        with db_session() as conn:
            cursor = conn.execute(
                """
                SELECT
                    s.year,
                    s.total_rounds,
                    s.champion_driver_id,
                    s.champion_constructor_id,
                    s.is_active,
                    COUNT(r.race_id) AS race_count
                FROM seasons s
                LEFT JOIN races r ON r.season_year = s.year
                GROUP BY s.year, s.total_rounds, s.champion_driver_id,
                         s.champion_constructor_id, s.is_active
                HAVING COUNT(r.race_id) > 0
                ORDER BY s.year DESC
                """
            )
            columns = col_map(cursor)
            return [
                SeasonOut(
                    year=raw[columns["year"]],
                    total_rounds=raw[columns["total_rounds"]],
                    champion_driver_id=raw[columns["champion_driver_id"]],
                    champion_constructor_id=raw[columns["champion_constructor_id"]],
                    is_active=bool(raw[columns["is_active"]]),
                    race_count=raw[columns["race_count"]],
                )
                for raw in cursor.fetchall()
            ]

    @staticmethod
    def get_season_races(year: int) -> List[RaceSummaryOut]:
        with db_session() as conn:
            query = _RACE_SUMMARY_QUERY + "WHERE r.season_year = ? ORDER BY r.round_number ASC"
            cursor = conn.execute(query, [year])
            columns = col_map(cursor)
            return [
                build_race_summary({k: raw[v] for k, v in columns.items()})
                for raw in cursor.fetchall()
            ]
