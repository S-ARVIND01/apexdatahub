"""
Phase 5 - Telemetry ingestion.

Pulls real FastF1 car/position telemetry for a race and persists it:

  * lap-level metadata   -> DuckDB ``laps`` table
  * per-sample channels  -> Parquet, one file per (race, driver)

Parquet layout::

    backend/data/parquet/telemetry/race_id=<race_id>/driver_id=<driver_id>.parquet

Columns: ``lap_number, distance, speed, throttle, brake, rpm, gear, drs,
drs_open, time, session_time, x, y``.

One file per driver means the API can serve a single driver/lap without
touching any other driver's data - "without downloading unnecessary data".

Telemetry comes from FastF1 or the OpenF1 fallback.
"""
from __future__ import annotations

import argparse
import logging
from typing import Dict, Iterator, List, Optional, Sequence, Tuple
from uuid import uuid4

import pandas as pd
from fastf1.exceptions import DataNotLoadedError

from backend.src.core.database import db_session, init_db
from backend.src.pipeline.extract import get_fastf1_race_session
from backend.src.pipeline.results_ingest import _driver_id_map, _register_driver_if_needed
from backend.src.services.telemetry_service import race_coverage, stored_laps, telemetry_parquet_path

logger = logging.getLogger(__name__)

# FastF1 DRS codes: 0/1 = off, 8 = eligible, 10 / 12 / 14 = open.
_DRS_OPEN_CODE = 10

# FastF1 position data (X / Y) is reported in decimetres, not metres.
# Verified empirically on 2024 Monza: the median ratio of the euclidean step to
# the travelled distance step over a lap is ~10.0 (e.g. LEC lap 33 -> 9.989).
# We normalise to metres on write so every consumer (circuit map, future replay)
# works in consistent SI units.
POSITION_UNITS_PER_METRE = 10.0

PARQUET_COLUMNS: List[str] = [
    "lap_number",
    "distance",
    "speed",
    "throttle",
    "brake",
    "rpm",
    "gear",
    "drs",
    "drs_open",
    "time",
    "session_time",
    "x",
    "y",
]

# Column order for the ``laps`` INSERT - keep in sync with init_db().
_LAP_INSERT_COLUMNS = (
    "lap_id, race_id, driver_id, lap_number, lap_time_sec, lap_time_str, "
    "sector_1_sec, sector_2_sec, sector_3_sec, compound, tyre_life, position, "
    "pit_in, pit_out, is_valid, has_telemetry"
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _lap_id(race_id: str, driver_id: str, lap_number: int) -> str:
    return f"lap_{race_id}_{driver_id}_{int(lap_number)}"


def _seconds(value) -> Optional[float]:
    """Convert a pandas Timedelta/NaT (or number) to seconds; None if missing."""
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "total_seconds"):
        try:
            return float(value.total_seconds())
        except (TypeError, ValueError):
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _format_laptime(seconds: Optional[float]) -> Optional[str]:
    """Format seconds as an F1 style lap time (e.g. ``1:23.226``)."""
    if seconds is None or seconds <= 0:
        return None
    minutes = int(seconds // 60)
    return f"{minutes}:{seconds % 60:06.3f}"


def _to_int(value) -> Optional[int]:
    if value is None or pd.isna(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _flag(value) -> bool:
    """True only when a value is present and truthy (NaN counts as False)."""
    if value is None or pd.isna(value):
        return False
    return bool(value)


def _iter_laps(laps_df) -> Iterator[Tuple[object, object]]:
    """Yield ``(index, Lap)`` pairs, tolerating a plain DataFrame slice."""
    if hasattr(laps_df, "iterlaps"):
        yield from laps_df.iterlaps()
        return
    for position in range(len(laps_df)):
        single = laps_df.iloc[[position]]
        if hasattr(single, "iterlaps"):
            yield from single.iterlaps()
        else:  # pragma: no cover - defensive, no telemetry methods available
            yield position, single.iloc[0]


def _resolve_race_id(conn, season: int, round_number: Optional[int], location: str) -> str:
    """
    Resolve the internal ``race_id`` for a FastF1 session.

    Prefers the curated DB row (matched on season + round) so ingested
    telemetry lines up with the existing seed data; otherwise derives a stable
    id from the session metadata.
    """
    if round_number is not None:
        row = conn.execute(
            "SELECT race_id FROM races WHERE season_year = ? AND round_number = ?",
            [season, int(round_number)],
        ).fetchone()
        if row:
            return str(row[0])
    slug = "".join(ch if ch.isalnum() else "_" for ch in str(location).lower()).strip("_")
    return f"{season}_{int(round_number or 0):02d}_{slug}"


def _sample_frame(lap) -> pd.DataFrame:
    """Normalise one lap's telemetry into the stored Parquet shape."""
    tel = lap.get_telemetry().add_distance()

    drs = tel["DRS"].astype("int64")
    frame = pd.DataFrame(
        {
            "distance": tel["Distance"].astype("float64"),
            "speed": tel["Speed"].astype("float64"),
            "throttle": tel["Throttle"].astype("float64"),
            "brake": tel["Brake"].astype("float64") * 100.0,
            "rpm": tel["RPM"].astype("float64"),
            "gear": tel["nGear"].astype("int64"),
            "drs": drs,
            "drs_open": drs >= _DRS_OPEN_CODE,
            "time": pd.to_timedelta(tel["Time"]).dt.total_seconds(),
            "session_time": pd.to_timedelta(tel["SessionTime"]).dt.total_seconds(),
            "x": (tel["X"].astype("float64") / POSITION_UNITS_PER_METRE) if "X" in tel.columns else float("nan"),
            "y": (tel["Y"].astype("float64") / POSITION_UNITS_PER_METRE) if "Y" in tel.columns else float("nan"),
        }
    )
    frame = frame.dropna(subset=["distance", "speed"])
    return frame.sort_values("distance").reset_index(drop=True)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def write_driver_trace(race_id: str, driver_id: str, frame: pd.DataFrame):
    """Replace sampled laps atomically and preserve other laps in the same file."""
    target = telemetry_parquet_path(race_id, driver_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    old_laps, old_positions = stored_laps(race_id, driver_id)
    if old_laps:
        old = pd.read_parquet(target, engine="pyarrow")
        new_positions = set(frame.dropna(subset=["x", "y", "session_time"])["lap_number"])
        frame = frame.loc[~frame["lap_number"].isin(old_positions - new_positions)]
        preserved = old.loc[~old["lap_number"].isin(frame["lap_number"])]
        frame = pd.concat([preserved, frame], ignore_index=True)
    staging = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
    try:
        frame.to_parquet(staging, index=False, engine="pyarrow")
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)
    return target


def sync_trace_flags(conn, race_id: str):
    """Persist the intersection of stored lap metadata and usable Parquet traces."""
    _, traces, _, _ = race_coverage(conn, race_id)
    conn.execute("UPDATE laps SET has_telemetry = false WHERE race_id = ? AND has_telemetry", [race_id])
    for driver_id, laps in traces.items():
        conn.execute(
            """UPDATE laps SET has_telemetry = true
               WHERE race_id = ? AND driver_id = ? AND lap_number IN (SELECT unnest(?))""",
            [race_id, driver_id, sorted(map(int, laps))],
        )


def ingest_race_telemetry(
    season: int,
    race: str | int,
    drivers: Optional[Sequence[str]] = None,
    laps: Optional[Sequence[int]] = None,
    all_drivers: bool = False,
) -> dict:
    """
    Ingest telemetry for a single race.

    ``drivers``    driver codes (e.g. ``["LEC", "NOR"]``); ignored when
                   ``all_drivers`` is True.
    ``laps``       explicit lap numbers; when omitted every lap of the selected
                   drivers is processed (pit/in-out laps are stored but flagged
                   ``is_valid = False``).

    Returns a summary dict with counts and the written Parquet files.
    """
    init_db()
    logger.info("Loading FastF1 session: season=%s race=%s (telemetry=True)", season, race)
    session = get_fastf1_race_session(season, race, telemetry=True)

    event = session.event
    round_number = event.get("RoundNumber")
    location = str(event.get("Location") or event.get("EventName") or race)

    with db_session() as conn:
        race_id = _resolve_race_id(conn, season, round_number, location)
        driver_map = _driver_id_map(conn, race_id)
        try:
            results = session.results
        except DataNotLoadedError:
            results = None
        if results is not None and not results.empty:
            for _, entry in results.iterrows():
                _register_driver_if_needed(conn, entry, driver_map)

    try:
        laps_df = session.laps
    except DataNotLoadedError:
        laps_df = pd.DataFrame()
    if laps_df.empty and (laps is not None or (drivers and not all_drivers)):
        raise RuntimeError(f"FastF1 lap timing is unavailable for {race_id}.")
    if not laps_df.empty and not all_drivers and drivers:
        wanted = {str(code).upper() for code in drivers}
        laps_df = laps_df[laps_df["Driver"].isin(wanted)]
    if laps is not None:
        wanted_laps = {int(n) for n in laps}
        laps_df = laps_df[laps_df["LapNumber"].isin(wanted_laps)]

    logger.info("Race id %s - processing %d laps (all_drivers=%s)", race_id, len(laps_df), all_drivers)

    frames_by_driver: Dict[str, List[pd.DataFrame]] = {}
    lap_rows: List[tuple] = []
    skipped_laps = 0

    for _, lap in _iter_laps(laps_df):
        code = str(lap["Driver"]).upper()
        driver_id = driver_map.get(code)
        if driver_id is None:
            skipped_laps += 1
            continue

        lap_number = _to_int(lap["LapNumber"])
        if lap_number is None:
            skipped_laps += 1
            continue

        lap_time_sec = _seconds(lap["LapTime"])
        pit_in = _flag(lap["PitInTime"] if "PitInTime" in lap.index else None)
        pit_out = _flag(lap["PitOutTime"] if "PitOutTime" in lap.index else None)
        accurate = True if pd.isna(lap.get("IsAccurate", True)) else bool(lap.get("IsAccurate", True))
        is_valid = bool(accurate and not pit_in and not pit_out and lap_time_sec is not None)

        try:
            frame = _sample_frame(lap)
        except Exception as exc:  # telemetry can be missing for some laps
            logger.warning("No telemetry for %s lap %s: %s", code, lap_number, exc)
            frame = pd.DataFrame(columns=PARQUET_COLUMNS)

        if not frame.empty:
            frame.insert(0, "lap_number", lap_number)
            frames_by_driver.setdefault(driver_id, []).append(frame)

        compound = lap["Compound"] if "Compound" in lap.index else None
        lap_rows.append(
            (
                _lap_id(race_id, driver_id, lap_number),
                race_id,
                driver_id,
                lap_number,
                lap_time_sec,
                _format_laptime(lap_time_sec),
                _seconds(lap["Sector1Time"] if "Sector1Time" in lap.index else None),
                _seconds(lap["Sector2Time"] if "Sector2Time" in lap.index else None),
                _seconds(lap["Sector3Time"] if "Sector3Time" in lap.index else None),
                None if compound is None or pd.isna(compound) else str(compound),
                _to_int(lap["TyreLife"] if "TyreLife" in lap.index else None),
                _to_int(lap["Position"] if "Position" in lap.index else None),
                pit_in,
                pit_out,
                is_valid,
                not frame.empty,
            )
        )

    # --- Write Parquet (one file per driver) -------------------------------
    written: List[str] = []
    sample_count = 0
    for driver_id, frames in frames_by_driver.items():
        combined = pd.concat(frames, ignore_index=True)[PARQUET_COLUMNS]
        target = write_driver_trace(race_id, driver_id, combined)
        written.append(str(target))
        sample_count += len(combined)

    # --- Persist lap metadata ---------------------------------------------
    with db_session() as conn:
        if lap_rows:
            conn.begin()
            conn.executemany(
                f"INSERT OR REPLACE INTO laps ({_LAP_INSERT_COLUMNS}) VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                lap_rows,
            )
            sync_trace_flags(conn, race_id)
            conn.commit()

    if not frames_by_driver and (all_drivers or not drivers) and laps is None:
        logger.info("FastF1 returned 0 car telemetry samples. Switching to OpenF1 fallback for %s...", race_id)
        try:
            from backend.src.pipeline.openf1_ingest import ingest_openf1_telemetry
            return ingest_openf1_telemetry(season, session.date.date(), race_id)
        except Exception as of1_exc:
            raise RuntimeError(
                f"FastF1 supplied no usable telemetry for {race_id}. OpenF1 fallback failed. {of1_exc}"
            ) from of1_exc

    summary = {
        "race_id": race_id,
        "drivers": len(frames_by_driver),
        "laps": len(lap_rows),
        "samples": sample_count,
        "skipped_laps": skipped_laps,
        "files": written,
    }
    logger.info(
        "Ingested %s: %d drivers, %d laps, %d samples, %d files",
        race_id, summary["drivers"], summary["laps"], summary["samples"], len(written),
    )
    return summary


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _csv(value: Optional[str]) -> Optional[List[str]]:
    if not value:
        return None
    return [part.strip() for part in value.split(",") if part.strip()]


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="ApexDataHub telemetry ingestion (Phase 5)")
    parser.add_argument("--season", type=int, default=2024, help="Season year (default: 2024)")
    parser.add_argument("--race", required=True, help="Race name, location or round number (e.g. monza)")
    parser.add_argument("--drivers", default=None, help="Comma-separated driver codes (e.g. LEC,NOR)")
    parser.add_argument("--laps", default=None, help="Comma-separated lap numbers (e.g. 33,34)")
    parser.add_argument("--all-drivers", action="store_true", help="Ingest every driver in the session")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    drivers = _csv(args.drivers)
    laps = [int(n) for n in _csv(args.laps)] if args.laps else None

    if not args.all_drivers and not drivers:
        logger.warning("Neither --drivers nor --all-drivers given; defaulting to ALL drivers.")
        args.all_drivers = True

    summary = ingest_race_telemetry(
        season=args.season,
        race=args.race,
        drivers=drivers,
        laps=laps,
        all_drivers=args.all_drivers,
    )

    print("\n=== Telemetry ingestion summary ===")
    print(f"race_id       : {summary['race_id']}")
    print(f"drivers       : {summary['drivers']}")
    print(f"laps          : {summary['laps']}")
    print(f"samples       : {summary['samples']}")
    print(f"skipped laps  : {summary['skipped_laps']}")
    print(f"parquet files : {len(summary['files'])}")
    return 0 if summary["samples"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
