"""Coverage-aware historical Grand Prix records."""

from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import RecordRowOut, RecordsOut


def get_records(entity: str, start: int | None, end: int | None) -> RecordsOut:
    constructor = entity == "team"
    # SQL identifiers come from the two supported entity types.
    key = "constructor_id" if constructor else "driver_id"
    name = "c.name" if constructor else "d.full_name"
    starts = "count(DISTINCT rr.race_id)" if constructor else "count(*)"
    with db_session() as conn:
        availability = conn.execute(
            """SELECT DISTINCT r.season_year FROM races r JOIN race_results rr USING (race_id)
               ORDER BY r.season_year""",
        ).fetchall()
        available = [year for year, in availability]
        years = [year for year in available if (start is None or year >= start) and (end is None or year <= end)]
        coverage = conn.execute(
            """SELECT count(DISTINCT rr.race_id),
                      count(DISTINCT q.race_id),
                      count(DISTINCT rr.race_id) FILTER (WHERE rr.fastest_lap_rank = 1)
               FROM race_results rr JOIN races r USING (race_id)
               LEFT JOIN race_sessions q ON q.race_id = r.race_id AND q.session_type = 'Q'
               WHERE r.season_year IN (SELECT unnest(?::INTEGER[]))""", [years],
        ).fetchone()
        rows = conn.execute(
            f"""WITH selected AS (
                    SELECT race_id FROM races WHERE season_year IN (SELECT unnest(?::INTEGER[]))
                ), poles AS (
                    SELECT q.{key} AS entity_id, count(*) AS poles
                    FROM qualifying_results q JOIN selected USING (race_id) WHERE q.position = 1
                    GROUP BY q.{key}
                ), classified AS (
                    SELECT rr.{key} AS entity_id, {starts} AS starts,
                           count(*) FILTER (WHERE rr.finish_position = 1) AS wins,
                           count(*) FILTER (WHERE rr.finish_position <= 3) AS podiums,
                           count(*) FILTER (WHERE rr.fastest_lap_rank = 1) AS fastest_laps,
                           sum(rr.grid_position - rr.finish_position) FILTER (WHERE rr.grid_position > 0) AS positions_gained,
                           max(rr.grid_position - rr.finish_position) FILTER (WHERE rr.grid_position > 0) AS best_grid_gain,
                           count(rr.finish_position) FILTER (WHERE rr.grid_position > 0) AS comparable_finishes
                    FROM race_results rr JOIN selected USING (race_id) GROUP BY rr.{key}
                )
                SELECT coalesce(a.entity_id, p.entity_id), {name}, coalesce(a.starts, 0),
                       coalesce(a.wins, 0),
                       CASE WHEN ? > 0 THEN coalesce(p.poles, 0) END,
                       coalesce(a.podiums, 0),
                       CASE WHEN ? > 0 THEN coalesce(a.fastest_laps, 0) END,
                       a.positions_gained, a.best_grid_gain, coalesce(a.comparable_finishes, 0)
                FROM classified a FULL JOIN poles p USING (entity_id)
                LEFT JOIN drivers d ON d.driver_id = coalesce(a.entity_id, p.entity_id)
                LEFT JOIN constructors c ON c.constructor_id = coalesce(a.entity_id, p.entity_id)
                WHERE {name} IS NOT NULL ORDER BY {name}""", [years, coverage[1], coverage[2]],
        ).fetchall()

    return RecordsOut(
        available_seasons=available, seasons=years, classified_races=coverage[0],
        qualifying_races=coverage[1], fastest_lap_races=coverage[2],
        rows=[RecordRowOut(
            entity_id=key, name=name, starts=starts, wins=wins, poles=poles,
            podiums=podiums, fastest_laps=fastest, positions_gained=gains,
            best_grid_gain=best_gain, comparable_finishes=finishes,
        ) for key, name, starts, wins, poles, podiums, fastest, gains, best_gain, finishes in rows],
    )
