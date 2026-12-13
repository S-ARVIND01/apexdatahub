"""Reconcile race and qualifying classifications using FastF1's Ergast source."""

from datetime import date
from collections import Counter, defaultdict
import logging
from time import sleep
from unicodedata import normalize

import pandas as pd
import requests
from fastf1 import Cache
from fastf1.ergast import Ergast

from backend.src.core.database import db_session, init_db
from backend.src.pipeline.extract import enable_fastf1_cache
from backend.src.pipeline.results_ingest import _format_duration
from backend.src.pipeline.transform import format_timedelta_to_laptime
from backend.src.pipeline.telemetry_ingest import sync_trace_flags


logger = logging.getLogger(__name__)


class ArchiveErgast(Ergast):
    """Use FastF1 parsing with pacing and retry for archive imports."""

    request = staticmethod(Cache.requests_get)

    @classmethod
    def _get(cls, url: str, params: dict) -> dict | list:
        for attempt in range(4):
            response = cls.request(url, params=params, timeout=(5, 20))
            if not getattr(response, "from_cache", False):
                sleep(0.35)
            if response.status_code not in (429, 502, 503, 504) or attempt == 3:
                response.raise_for_status()
                return response.json()
            retry_after = response.headers.get("Retry-After", "")
            delay = max(2 ** (attempt + 1), int(retry_after) if retry_after.isdecimal() else 0)
            logger.warning("Jolpica HTTP %s. Retrying in %s seconds.", response.status_code, delay)
            sleep(delay)
        raise RuntimeError("Jolpica retries exhausted.")


class FreshErgast(ArchiveErgast):
    """Use an uncached transport for scheduled refreshes."""

    request = staticmethod(requests.get)


def _season_classifications(fetch, season):
    page = fetch(season=season, limit=100)
    expected = page.total_results
    rounds = {}
    seen = 0
    while True:
        if not page.content:
            break
        for number, frame in zip(page.description["round"], page.content, strict=True):
            rounds.setdefault(int(number), []).extend(frame.to_dict("records"))
            seen += len(frame)
        if seen >= expected:
            break
        page = fetch(season=season, limit=100, offset=seen)
    if seen != expected:
        raise ValueError("The source returned an incomplete season response.")
    return rounds


def _optional(entry, key, convert):
    value = entry.get(key)
    return None if pd.isna(value) else convert(value)


_TEAM_ALIASES = {"alphatauri": "rb", "alfa": "sauber", "racing_bulls": "rb"}


def _team(conn, entry, teams, season):
    source_id = entry["constructorId"]
    team_id = _TEAM_ALIASES.get(source_id, source_id) if season >= 2023 else source_id
    if team_id not in teams:
        name = entry["constructorName"]
        conn.execute(
            "INSERT INTO constructors VALUES (?, ?, ?, ?, '#94A3B8', NULL)",
            [team_id, name, name, entry["constructorNationality"]],
        )
        teams.add(team_id)
    return team_id


def _driver_key(code, first, last):
    def letters(name):
        return "".join(char for char in normalize("NFKD", name.casefold()) if char.isalnum())

    return code, letters(first), letters(last)


def _identity(conn, entry, drivers, teams, season):
    source_id = entry["driverId"]
    code = _optional(entry, "driverCode", str) or ""
    if not isinstance(source_id, str) or not source_id:
        raise ValueError("A classification entry is missing a driver identity.")
    first, last = entry["givenName"], entry["familyName"]
    key = _driver_key(code, first, last)
    driver_id = drivers.get(key, source_id)
    team_id = _team(conn, entry, teams, season)
    if key not in drivers:
        number = _optional(entry, "driverNumber", int)
        conn.execute(
            """INSERT INTO drivers VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
               ON CONFLICT (driver_id) DO NOTHING""",
            [driver_id, number, code, first, last, f"{first} {last}",
             entry["driverNationality"], number, team_id],
        )
        drivers[key] = driver_id
    return driver_id, team_id


def _race_row(race_id, driver_id, team_id, entry, winner_laps, pit_counts):
    position_text = str(entry["positionText"])
    position = int(position_text) if position_text.isdecimal() else None
    source_time = entry.get("totalRaceTime")
    race_time = None if pd.isna(source_time) else source_time
    winner = int(entry["position"]) == 1
    laps_completed = int(entry["laps"])
    status = entry["status"]
    gap = None
    if winner:
        gap = "Leader"
    elif status == "Lapped" and winner_laps > laps_completed:
        laps_down = winner_laps - laps_completed
        gap = f"+{laps_down} {'Lap' if laps_down == 1 else 'Laps'}"
    elif race_time is not None and position is not None:
        gap = f"+{race_time.total_seconds():.3f}"
    return (
        f"res_{race_id}_{driver_id}", race_id, driver_id, team_id,
        int(entry["grid"]), position, position_text, float(entry["points"]),
        laps_completed, status,
        _optional(entry, "totalRaceTimeMillis", int) if winner else None,
        _format_duration(race_time) if winner else None,
        gap,
        None,
        _optional(entry, "fastestLapRank", int),
        _optional(entry, "fastestLapTime", format_timedelta_to_laptime),
        _optional(entry, "fastestLapAvgSpeed", float),
        pit_counts.get(driver_id, 0),
    )


def _import_calendar(conn, season, schedule, result_rounds):
    previous = conn.execute(
        "SELECT race_id, round_number, circuit_id, race_name, race_date FROM races WHERE season_year = ?",
        [season],
    ).fetchall()
    used = set()
    circuit_counts = Counter(row["circuitId"] for row in schedule)
    conn.execute(
        """INSERT INTO seasons (year, total_rounds, is_active) VALUES (?, ?, false)
           ON CONFLICT (year) DO UPDATE SET total_rounds = excluded.total_rounds""",
        [season, len(schedule)],
    )
    calendar = []
    for row in schedule:
        circuit = row["circuitId"]
        round_number = int(row["round"])
        race_date = row["raceDate"].date()
        candidates = [old for old in previous if old[0] not in used]
        exact = next((old for old in candidates if old[1] == round_number
                      and (old[2] == circuit or (old[3] == row["raceName"] and old[4] == race_date.isoformat()))), None)
        by_circuit = [old for old in candidates if old[2] == circuit]
        matched = exact or (by_circuit[0] if len(by_circuit) == 1 and circuit_counts[circuit] == 1 else None)
        race_id = matched[0] if matched else f"{season}_{round_number:02d}_{circuit}"
        used.add(race_id)
        status = ("COMPLETED" if round_number in result_rounds else
                  "RESULTS_PENDING" if race_date <= date.today() else "SCHEDULED")
        conn.execute(
            """INSERT INTO circuits (circuit_id, circuit_name, country, city) VALUES (?, ?, ?, ?)
               ON CONFLICT (circuit_id) DO NOTHING""",
            [circuit, row["circuitName"], row["country"], row["locality"]],
        )
        conn.execute(
            """INSERT INTO races (race_id, season_year, round_number, race_name,
                                  circuit_id, race_date, laps_total, status)
               VALUES (?, ?, ?, ?, ?, ?, 0, ?)
               ON CONFLICT (race_id) DO UPDATE SET
                   round_number = excluded.round_number, race_name = excluded.race_name,
                   race_date = excluded.race_date,
                   status = CASE WHEN races.winner_driver_id IS NOT NULL THEN 'COMPLETED'
                                 ELSE excluded.status END""",
            [race_id, season, round_number, row["raceName"], circuit, race_date.isoformat(), status],
        )
        calendar.append((round_number, race_id))
    for race_id, *_ in previous:
        if race_id in used:
            continue
        conn.execute(
            "UPDATE races SET status = 'CANCELLED' WHERE race_id = ? AND winner_driver_id IS NULL",
            [race_id],
        )
    return calendar


def _standings_rows(response):
    rows = [row for frame in response.content for row in frame.to_dict("records")]
    if len(rows) != response.total_results:
        raise ValueError("The source returned incomplete standings.")
    return rows


def discover_calendars(start, end):
    """Import an inclusive range of calendars without downloading classifications."""
    init_db()
    enable_fastf1_cache()
    source = ArchiveErgast()
    schedules = defaultdict(list)
    offset = 0
    while True:
        page = source.get_race_schedule(season=None, limit=100, offset=offset)
        for race in page.to_dict("records"):
            year = int(race["season"])
            if start <= year <= end:
                schedules[year].append(race)
        offset += len(page)
        if offset >= page.total_results:
            break
        if page.empty:
            raise ValueError("Jolpica returned an incomplete calendar.")
    requested = set(range(start, end + 1))
    if schedules.keys() != requested:
        raise ValueError(f"Calendar is missing seasons: {sorted(requested - schedules.keys())}")
    for year, schedule in schedules.items():
        if len({int(race["round"]) for race in schedule}) != len(schedule):
            raise ValueError(f"Duplicate calendar rounds in {year}.")
    with db_session() as conn:
        conn.begin()
        for year, schedule in sorted(schedules.items()):
            _import_calendar(conn, year, schedule, {})
        conn.commit()
    return {year: len(rows) for year, rows in sorted(schedules.items())}


def _replace_standings(conn, season, driver_rows, constructor_rows, drivers, teams):
    # A source row with no rank is not a classified championship standing.
    driver_rows = [entry for entry in driver_rows if _optional(entry, "position", int) is not None]
    constructor_rows = [entry for entry in constructor_rows if _optional(entry, "position", int) is not None]
    podiums = conn.execute(
        """SELECT rr.driver_id, rr.constructor_id FROM race_results rr JOIN races r USING (race_id)
           WHERE r.season_year = ? AND rr.finish_position <= 3""", [season],
    ).fetchall()
    driver_podiums = Counter(driver for driver, _ in podiums)
    team_podiums = Counter(team for _, team in podiums)
    leading_driver = leading_team = None
    if driver_rows:
        conn.execute("DELETE FROM driver_standings WHERE season_year = ?", [season])
        for entry in driver_rows:
            driver, team = _identity(conn, {
                **entry, "constructorId": entry["constructorIds"][-1],
                "constructorName": entry["constructorNames"][-1],
                "constructorNationality": entry["constructorNationalities"][-1],
            }, drivers, teams, season)
            position = int(entry["position"])
            conn.execute("INSERT INTO driver_standings VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         [f"ds_{season}_{driver}", season, driver, team, position, entry["points"],
                          entry["wins"], driver_podiums[driver]])
            if position == 1:
                leading_driver = driver
    if constructor_rows:
        conn.execute("DELETE FROM constructor_standings WHERE season_year = ?", [season])
        for entry in constructor_rows:
            team = _team(conn, entry, teams, season)
            position = int(entry["position"])
            conn.execute("INSERT INTO constructor_standings VALUES (?, ?, ?, ?, ?, ?, ?)",
                         [f"cs_{season}_{team}", season, team, position, entry["points"],
                          entry["wins"], team_podiums[team]])
            if position == 1:
                leading_team = team
    return leading_driver, leading_team


def _import_round(conn, season, race_id, results, qualifying, drivers, teams):
    sessions = []
    if results:
        pit_counts = dict(conn.execute(
            "SELECT driver_id, count(*) FROM pit_stops WHERE race_id = ? GROUP BY driver_id",
            [race_id],
        ).fetchall())
        winner_laps = next(int(row["laps"]) for row in results if row["position"] == 1)
        rows = []
        for entry in results:
            driver, team = _identity(conn, entry, drivers, teams, season)
            rows.append(_race_row(race_id, driver, team, entry, winner_laps, pit_counts))
        conn.execute("DELETE FROM race_results WHERE race_id = ?", [race_id])
        conn.executemany(
            "INSERT INTO race_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows,
        )
        winner = next(row for row in rows if row[5] == 1)
        fastest = next((row for row in rows if row[14] == 1), None)
        conn.execute(
            """UPDATE races SET winner_driver_id = ?, winner_constructor_id = ?, laps_total = ?,
               fastest_lap_driver_id = ?, fastest_lap_time = ?, status = 'COMPLETED' WHERE race_id = ?""",
            [winner[2], winner[3], winner[8], fastest[2] if fastest else None,
             fastest[15] if fastest else None, race_id],
        )
        sync_trace_flags(conn, race_id)
        sessions.append((race_id, "R", len(rows)))
    if qualifying:
        rows = []
        for entry in qualifying:
            driver, team = _identity(conn, entry, drivers, teams, season)
            times = tuple(_optional(entry, part, lambda value: value.total_seconds()) for part in ("Q1", "Q2", "Q3"))
            rows.append((race_id, driver, team, int(entry["position"]), *times))
        conn.execute("DELETE FROM qualifying_results WHERE race_id = ?", [race_id])
        conn.executemany("INSERT INTO qualifying_results VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        pole = next((row for row in rows if row[3] == 1), None)
        if pole:
            pole_time = next((time for time in reversed(pole[4:]) if time is not None), None)
            conn.execute("UPDATE races SET pole_driver_id = ?, pole_lap_time = ? WHERE race_id = ?",
                         [pole[1], format_timedelta_to_laptime(pole_time), race_id])
        sessions.append((race_id, "Q", len(rows)))
    if sessions:
        conn.executemany(
            "INSERT OR REPLACE INTO race_sessions VALUES (?, ?, 'FastF1 Ergast (Jolpica)', ?)", sessions,
        )


def reconcile_classifications(season, *, discover=False, fresh=False):
    """Reconcile stored data, optionally discovering the calendar and standings."""
    init_db()
    if not fresh:
        enable_fastf1_cache()
    source = FreshErgast() if fresh else ArchiveErgast()
    race_rounds = _season_classifications(source.get_race_results, season)
    qualifying_rounds = _season_classifications(source.get_qualifying_results, season)
    if discover:
        schedule = source.get_race_schedule(season=season, limit=100).to_dict("records")
        round_numbers = {int(row["round"]) for row in schedule}
        if (not schedule or len(round_numbers) != len(schedule)
                or not (race_rounds.keys() | qualifying_rounds.keys()) <= round_numbers):
            raise ValueError("Source classifications do not match a valid published calendar.")
        driver_standings = _standings_rows(source.get_driver_standings(season=season, limit=100))
        constructor_standings = _standings_rows(source.get_constructor_standings(season=season, limit=100))

    with db_session() as conn:
        conn.begin()
        if discover:
            calendar = _import_calendar(conn, season, schedule, race_rounds)
        else:
            calendar = conn.execute(
                "SELECT round_number, race_id FROM races WHERE season_year = ? ORDER BY round_number",
                [season],
            ).fetchall()
            round_numbers = {number for number, _ in calendar}
            if not calendar or round_numbers != race_rounds.keys() or round_numbers != qualifying_rounds.keys():
                raise ValueError("Stored calendar and source race/qualifying rounds do not match. Try --discover.")
        drivers = {
            _driver_key(code, first, last): driver_id
            for code, first, last, driver_id in conn.execute(
                "SELECT code, first_name, last_name, driver_id FROM drivers"
            ).fetchall()
        }
        teams = {team for team, in conn.execute("SELECT constructor_id FROM constructors").fetchall()}
        for number, race_id in calendar:
            _import_round(conn, season, race_id, race_rounds.get(number, []), qualifying_rounds.get(number, []), drivers, teams)
        if discover:
            driver, team = _replace_standings(conn, season, driver_standings, constructor_standings, drivers, teams)
            if season == date.today().year:
                conn.execute("UPDATE seasons SET is_active = false WHERE year < ? AND is_active", [season])
            if round_numbers == race_rounds.keys() and max(row["raceDate"].date() for row in schedule) <= date.today():
                conn.execute(
                    """UPDATE seasons SET champion_driver_id = coalesce(?, champion_driver_id),
                       champion_constructor_id = coalesce(?, champion_constructor_id), is_active = false WHERE year = ?""",
                    [driver, team, season],
                )
            else:
                conn.execute("UPDATE seasons SET is_active = ? WHERE year = ?", [season == date.today().year, season])
        conn.commit()

    return {"rounds": len(calendar), "race_results": sum(map(len, race_rounds.values())),
            "qualifying_results": sum(map(len, qualifying_rounds.values()))}
