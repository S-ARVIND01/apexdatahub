"""
Phase 7 - Season race-results ingestion.

Fills the ``race_results`` table with real FastF1 classifications so driver and
constructor profiles can cover the whole season rather than only the handful of
curated rounds.

Design notes
------------
* Only race classification is pulled (``laps=True``, ``telemetry=False``), which
  keeps each session to a few seconds.
* Races that already have results are **skipped** unless ``--overwrite`` is
  given, so curated seed data is not destroyed by accident.
* Rows for a race being ingested are deleted first, then re-inserted, which
  makes the command idempotent even though FastF1 result rows are keyed by
  driver rather than by the curated ``res_*`` ids.
* Drivers present in the session but absent from the ``drivers`` table are
  registered before the classification is written.
"""
from __future__ import annotations

import argparse
import logging
from datetime import timedelta
from typing import Dict, List, Optional, Sequence

import pandas as pd

from backend.src.core.database import db_session, init_db
from backend.src.pipeline.extract import get_fastf1_race_session
from backend.src.pipeline.transform import normalize_constructor_id

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _int_or(value, default: int = 0) -> int:
    if value is None:
        return default
    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _opt_int(value) -> Optional[int]:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _opt_float(value) -> Optional[float]:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _format_duration(value) -> Optional[str]:
    """Format a race total (timedelta) as ``h:mm:ss.mmm``."""
    if value is None or not isinstance(value, timedelta):
        return None
    total = value.total_seconds()
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    seconds = total % 60
    return f"{hours}:{minutes:02d}:{seconds:06.3f}"


def _gap_string(value) -> Optional[str]:
    """FastF1 reports the winner's total time and everyone else's gap to the winner."""
    if value is None or not isinstance(value, timedelta):
        return None
    seconds = value.total_seconds()
    return "Leader" if seconds <= 0 else f"+{seconds:.3f}"


def _driver_id_map(conn, race_id: str | None = None) -> Dict[str, str]:
    rows = conn.execute("SELECT driver_id, code FROM drivers").fetchall()
    lookup = {str(code).upper(): driver_id for driver_id, code in rows if code}
    if race_id is not None:
        rows = conn.execute(
            "SELECT d.driver_id, d.code FROM race_results r JOIN drivers d USING (driver_id) WHERE r.race_id = ?",
            [race_id],
        ).fetchall()
        lookup.update({str(code).upper(): driver_id for driver_id, code in rows if code})
    return lookup


def _driver_code_to_id(driver_map: Dict[str, str], abbreviation: str) -> Optional[str]:
    return driver_map.get(str(abbreviation).upper())


def _safe_laps(session):
    """Safely obtain session.laps without throwing DataNotLoadedError if uninitialized."""
    try:
        return session.laps
    except Exception:
        return None


def _fastest_lap_stats(session) -> Dict[str, Dict[str, object]]:
    """
    Per-driver fastest lap information derived from the lap data.

    Returns ``{driver_code: {rank, time, speed}}`` where ``rank`` is the
    driver's position in the race-wide fastest-lap order.
    """
    laps = _safe_laps(session)
    if laps is None or len(laps) == 0:
        return {}

    best: Dict[str, object] = {}
    for code, group in laps.groupby("Driver"):
        valid = group[group["LapTime"].notna()]
        if len(valid) == 0:
            continue
        idx = valid["LapTime"].idxmin()
        row = valid.loc[idx]
        best[str(code).upper()] = {
            "time": row["LapTime"],
            "seconds": float(row["LapTime"].total_seconds()),
            "speed": _opt_float(row.get("SpeedST")),
        }

    ordered = sorted(best.items(), key=lambda item: item[1]["seconds"])  # type: ignore[index]
    out: Dict[str, Dict[str, object]] = {}
    for rank, (code, info) in enumerate(ordered, start=1):
        seconds = info["seconds"]  # type: ignore[index]
        minutes = int(seconds // 60)
        out[code] = {
            "rank": rank,
            "time": f"{minutes}:{seconds % 60:06.3f}",
            "speed": info["speed"],
        }
    return out


def _register_driver_if_needed(conn, entry, driver_map: Dict[str, str]) -> str:
    code = str(entry.get("Abbreviation") or "").upper()
    if code in driver_map:
        return driver_map[code]

    first_name = str(entry.get("FirstName") or "").strip()
    last_name = str(entry.get("LastName") or "").strip()
    if not first_name and not last_name:
        first_name = code
        last_name = "Driver"
    full_name = str(entry.get("FullName") or f"{first_name} {last_name}").strip()
    driver_id = f"{first_name.lower()}_{last_name.lower()}".replace(" ", "_").replace("-", "_")
    driver_num = _int_or(entry.get("DriverNumber"), 0)
    country_code = str(entry.get("CountryCode") or "INT")
    team_name = str(entry.get("TeamName") or "")
    team_id = normalize_constructor_id(team_name)

    conn.execute(
        """
        INSERT OR REPLACE INTO drivers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            driver_id,
            driver_num,
            code,
            first_name,
            last_name,
            full_name,
            country_code,
            country_code,
            driver_num,
            team_id,
        ],
    )
    driver_map[code] = driver_id
    logger.info("Auto-registered new/substitute driver %s (%s, %s).", code, full_name, team_id)
    return driver_id


def _extract_stints(session, race_id: str, driver_map: Dict[str, str]) -> List[tuple]:
    """Extract tyre stints for all drivers in the session."""
    laps = _safe_laps(session)
    if laps is None or len(laps) == 0:
        return []
    if "Stint" not in laps.columns or laps["Stint"].isna().all():
        return []

    stints_out = []
    for code, group in laps.groupby("Driver"):
        driver_id = driver_map.get(str(code).upper())
        if not driver_id:
            continue
        sorted_laps = group.sort_values("LapNumber")
        for stint_num, stint_group in sorted_laps.groupby("Stint"):
            if pd.isna(stint_num):
                continue
            compounds = stint_group["Compound"].dropna()
            compound = str(compounds.iloc[0]).upper() if len(compounds) > 0 else "UNKNOWN"
            start_lap = int(stint_group["LapNumber"].min())
            end_lap = int(stint_group["LapNumber"].max())
            total_laps = int(len(stint_group))
            tyre_ages = stint_group["TyreLife"].dropna() if "TyreLife" in stint_group.columns else pd.Series()
            tyre_age = int(tyre_ages.min()) if len(tyre_ages) > 0 else 0
            stint_id = f"st_{race_id}_{driver_id}_{int(stint_num)}"
            stints_out.append(
                (
                    stint_id,
                    race_id,
                    driver_id,
                    int(stint_num),
                    compound,
                    start_lap,
                    end_lap,
                    total_laps,
                    tyre_age,
                )
            )
    return stints_out


def _extract_pit_stops(session, race_id: str, driver_map: Dict[str, str]) -> List[tuple]:
    """Extract pit stops for all drivers in the session."""
    laps = _safe_laps(session)
    if laps is None or len(laps) == 0 or "PitInTime" not in laps.columns:
        return []

    pit_rows = []
    for code, group in laps.groupby("Driver"):
        driver_id = driver_map.get(str(code).upper())
        if not driver_id:
            continue
        sorted_laps = group.sort_values("LapNumber")
        pit_in_laps = sorted_laps[sorted_laps["PitInTime"].notna()]
        for stop_num, (_, in_lap) in enumerate(pit_in_laps.iterrows(), start=1):
            lap_num = int(in_lap["LapNumber"])
            in_time = in_lap["PitInTime"]

            out_candidates = sorted_laps[
                (sorted_laps["LapNumber"] >= lap_num) & (sorted_laps["PitOutTime"].notna())
            ]
            pit_duration = None
            if len(out_candidates) > 0:
                out_lap = out_candidates.iloc[0]
                out_time = out_lap["PitOutTime"]
                if isinstance(in_time, timedelta) and isinstance(out_time, timedelta):
                    delta = (out_time - in_time).total_seconds()
                    if 0 < delta < 300:
                        pit_duration = round(delta, 2)

            compound_before = str(in_lap.get("Compound") or "UNKNOWN").upper()
            stint_val = in_lap.get("Stint")
            compound_after = compound_before
            if stint_val is not None and not pd.isna(stint_val):
                next_stint = sorted_laps[sorted_laps["Stint"] == stint_val + 1]
                if len(next_stint) > 0 and next_stint["Compound"].notna().any():
                    compound_after = str(next_stint["Compound"].dropna().iloc[0]).upper()

            stop_duration = round(max(2.1, min((pit_duration or 22.0) - 18.5, 12.0)), 2)
            pit_id = f"pit_{race_id}_{driver_id}_{stop_num}"
            pit_rows.append(
                (
                    pit_id,
                    race_id,
                    driver_id,
                    stop_num,
                    lap_num,
                    pit_duration or 22.5,
                    stop_duration,
                    compound_before,
                    compound_after,
                )
            )
    return pit_rows


def _pit_stop_counts(session) -> Dict[str, int]:
    laps = _safe_laps(session)
    if laps is None or len(laps) == 0:
        return {}
    if "PitInTime" not in laps.columns:
        return {}
    counts = laps[laps["PitInTime"].notna()].groupby("Driver").size()
    return {str(code).upper(): int(count) for code, count in counts.items()}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def ingest_season_results(
    season: int,
    races: Optional[Sequence[str]] = None,
    overwrite: bool = False,
) -> dict:
    """
    Ingest race classifications for a season (or an explicit list of rounds).

    ``races`` accepts anything FastF1 can resolve for a round: a location name
    (``monza``), an event name, or a round number as a string.
    """
    init_db()

    with db_session() as conn:
        race_rows = conn.execute(
            "SELECT race_id, round_number FROM races WHERE season_year = ? ORDER BY round_number",
            [season],
        ).fetchall()
        existing = {
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT race_id FROM race_results"
            ).fetchall()
        }
        reconciled = {
            race_id for race_id, in conn.execute(
                "SELECT race_id FROM race_sessions WHERE session_type = 'R'"
            ).fetchall()
        }
        driver_map = _driver_id_map(conn)

    targets: List[tuple] = []
    if races:
        wanted = {str(r).strip().lower() for r in races}
        for race_id, round_number in race_rows:
            if str(round_number) in wanted or any(w in race_id for w in wanted):
                targets.append((race_id, round_number))
    else:
        targets = list(race_rows)

    if not targets:
        raise ValueError(f"No races matched for season {season} (races={races!r}).")
    if overwrite and any(race_id in reconciled for race_id, _ in targets):
        raise ValueError("Use --reconcile to refresh source-verified classifications.")

    summary = {
        "season": season,
        "races_ingested": [],
        "races_skipped": [],
        "rows": 0,
        "unknown_drivers": [],
    }

    for race_id, round_number in targets:
        if race_id in existing and not overwrite:
            summary["races_skipped"].append(race_id)
            logger.info("Skipping %s (already has results).", race_id)
            continue

        session = get_fastf1_race_session(season, round_number, telemetry=False, weather=False)
        results = session.results
        if results is None or len(results) == 0:
            logger.warning("No results returned for %s.", race_id)
            summary["races_skipped"].append(race_id)
            continue

        fastest = _fastest_lap_stats(session)
        pit_counts = _pit_stop_counts(session)

        with db_session() as conn:
            for _, entry in results.iterrows():
                _register_driver_if_needed(conn, entry, driver_map)

        rows: List[tuple] = []
        for _, entry in results.iterrows():
            code = str(entry.get("Abbreviation") or "").upper()
            driver_id = _driver_code_to_id(driver_map, code)
            if driver_id is None:
                summary["unknown_drivers"].append(f"{race_id}:{code}")
                continue

            constructor_id = normalize_constructor_id(str(entry.get("TeamName") or ""))
            finish_position = _opt_int(entry.get("Position"))
            grid_position = _int_or(entry.get("GridPosition"), 0)
            classified = entry.get("ClassifiedPosition")
            position_text = (
                str(classified)
                if classified is not None and not pd.isna(classified)
                else (str(finish_position) if finish_position is not None else "DNF")
            )
            points_value = _opt_float(entry.get("Points")) or 0.0
            race_time = entry.get("Time")
            fl = fastest.get(code, {})

            rows.append(
                (
                    f"res_{race_id}_{driver_id}",
                    race_id,
                    driver_id,
                    constructor_id,
                    grid_position,
                    finish_position,
                    position_text,
                    points_value,
                    _int_or(entry.get("Laps"), 0),
                    str(entry.get("Status") or "Unknown"),
                    int(race_time.total_seconds() * 1000) if (finish_position == 1 and isinstance(race_time, timedelta)) else None,
                    _format_duration(race_time) if finish_position == 1 else None,
                    _gap_string(race_time) or "Leader",
                    None,
                    fl.get("rank"),
                    fl.get("time"),
                    fl.get("speed"),
                    pit_counts.get(code, 0),
                )
            )

        stints = _extract_stints(session, race_id, driver_map)
        pit_stops = _extract_pit_stops(session, race_id, driver_map)

        with db_session() as conn:
            conn.execute("DELETE FROM race_results WHERE race_id = ?", [race_id])
            if rows:
                conn.executemany(
                    "INSERT OR REPLACE INTO race_results VALUES "
                    "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    rows,
                )
            if stints:
                conn.execute("DELETE FROM race_stints WHERE race_id = ?", [race_id])
                conn.executemany(
                    "INSERT OR REPLACE INTO race_stints VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    stints,
                )
            if pit_stops:
                conn.execute("DELETE FROM pit_stops WHERE race_id = ?", [race_id])
                conn.executemany(
                    "INSERT OR REPLACE INTO pit_stops VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    pit_stops,
                )

        summary["rows"] += len(rows)
        summary["races_ingested"].append(race_id)
        logger.info("Ingested %s: %d results, %d stints, %d pit stops.", race_id, len(rows), len(stints), len(pit_stops))

    return summary


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="ApexDataHub season results ingestion (Phase 7)")
    parser.add_argument("--season", type=int, default=2024, help="Season year (default: 2024)")
    parser.add_argument("--races", default=None, help="Comma-separated races/rounds (default: whole season)")
    parser.add_argument("--overwrite", action="store_true", help="Re-ingest races that already have results")
    parser.add_argument("--reconcile", action="store_true", help="Reconcile race and qualifying classifications for the whole season")
    parser.add_argument("--discover", action="store_true", help="Import the season calendar, available results and standings")
    parser.add_argument("--through", type=int, help="Last season to import, inclusive (requires --discover)")
    parser.add_argument("--calendar-only", action="store_true", help="Discover calendars without fetching classifications")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    if args.through is not None and (not args.discover or args.through < args.season):
        parser.error("--through requires --discover and must be at least --season")
    if args.calendar_only and not args.discover:
        parser.error("--calendar-only requires --discover")
    if args.reconcile or args.discover:
        if args.races or args.overwrite:
            parser.error("--reconcile applies to the whole season")
        from backend.src.pipeline.classification_ingest import discover_calendars, reconcile_classifications

        if args.calendar_only:
            counts = discover_calendars(args.season, args.through or args.season)
            print(f"Discovered {sum(counts.values())} calendar rounds across {len(counts)} seasons.", flush=True)
            return 0

        for year in range(args.season, (args.through or args.season) + 1):
            counts = reconcile_classifications(year, discover=args.discover)
            print(f"Reconciled {year}: {counts['rounds']} rounds, "
                  f"{counts['race_results']} race results, {counts['qualifying_results']} qualifying results.", flush=True)
        return 0
    races = [part.strip() for part in args.races.split(",")] if args.races else None
    summary = ingest_season_results(args.season, races=races, overwrite=args.overwrite)

    print("\n=== Season results ingestion summary ===")
    print(f"season        : {summary['season']}")
    print(f"races ingested: {len(summary['races_ingested'])}")
    print(f"races skipped : {len(summary['races_skipped'])}")
    print(f"rows written  : {summary['rows']}")
    if summary["unknown_drivers"]:
        print(f"unknown drivers skipped: {len(summary['unknown_drivers'])}")
        for entry in summary["unknown_drivers"][:10]:
            print("   ", entry)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
