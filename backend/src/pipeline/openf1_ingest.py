"""
OpenF1 Telemetry Ingestion Pipeline.

Fetches genuine, high-frequency car telemetry (speed, throttle, brake, RPM,
gear, DRS) and track positions from the public historical OpenF1 API
(https://openf1.org).
"""
from __future__ import annotations

import concurrent.futures
import logging
from datetime import date
from typing import Dict, List, Optional
import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from backend.src.core.database import db_session
from backend.src.pipeline.results_ingest import _driver_id_map
from backend.src.pipeline.telemetry_ingest import sync_trace_flags, write_driver_trace

logger = logging.getLogger(__name__)

OPENF1_BASE = "https://api.openf1.org/v1"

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

_LAP_INSERT_COLUMNS = (
    "lap_id, race_id, driver_id, lap_number, lap_time_sec, lap_time_str, "
    "sector_1_sec, sector_2_sec, sector_3_sec, compound, tyre_life, position, "
    "pit_in, pit_out, is_valid, has_telemetry"
)


def _format_laptime(seconds: Optional[float]) -> Optional[str]:
    if seconds is None or seconds <= 0:
        return None
    minutes = int(seconds // 60)
    return f"{minutes}:{seconds % 60:06.3f}"


def find_openf1_session(year: int, race_date: date) -> Optional[int]:
    """Match the race by its scheduled UTC date, independent of round ordering."""
    response = requests.get(
        f"{OPENF1_BASE}/sessions",
        params={"year": year, "session_name": "Race"},
        timeout=10,
    )
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise RuntimeError(f"OpenF1 session lookup returned HTTP {response.status_code}.")
    matches = [
        session for session in response.json()
        if str(session.get("date_start", ""))[:10] == race_date.isoformat()
    ]
    return int(matches[0]["session_key"]) if len(matches) == 1 else None


def _fetch_driver_telemetry(session_key: int, driver_number: int, include_position: bool = True) -> tuple[int, pd.DataFrame, pd.DataFrame]:
    """Fetch raw car_data and location records for one driver from OpenF1."""
    try:
        params = {"session_key": session_key, "driver_number": driver_number}
        retry = Retry(total=3, backoff_factor=1.0, status_forcelist=(429, 500, 502, 503, 504))
        with requests.Session() as http:
            http.mount("https://", HTTPAdapter(max_retries=retry))
            car = http.get(f"{OPENF1_BASE}/car_data", params=params, timeout=(8, 45))
            car.raise_for_status()
            if not include_position:
                return driver_number, pd.DataFrame(car.json()), pd.DataFrame()
            try:
                location = http.get(f"{OPENF1_BASE}/location", params=params, timeout=(8, 45))
                location.raise_for_status()
                positions = pd.DataFrame(location.json())
            except (requests.RequestException, ValueError) as exc:
                logger.warning("No OpenF1 positions for driver %s: %s", driver_number, exc)
                positions = pd.DataFrame()
            return driver_number, pd.DataFrame(car.json()), positions
    except Exception as exc:
        logger.warning("Failed fetching OpenF1 data for driver %s: %s", driver_number, exc)
        return driver_number, pd.DataFrame(), pd.DataFrame()


def ingest_openf1_telemetry(
    season: int,
    race_date: date,
    race_id: str,
    *,
    selected_driver_id: str | None = None,
) -> dict:
    """
    Ingest genuine telemetry from OpenF1 and persist it into Parquet files
    and DuckDB laps table.
    """
    session_key = find_openf1_session(season, race_date)
    if not session_key:
        raise RuntimeError(f"No matching OpenF1 race session for {race_date}.")

    logger.info("Found OpenF1 session_key=%s for race_id=%s. Downloading laps and driver list...", session_key, race_id)

    r_drivers = requests.get(f"{OPENF1_BASE}/drivers", params={"session_key": session_key}, timeout=10)
    r_drivers.raise_for_status()
    num_to_code = {
        int(driver["driver_number"]): str(driver.get("name_acronym") or "").upper()
        for driver in r_drivers.json() if driver.get("driver_number") is not None
    }
    with db_session() as conn:
        code_to_driver_id = _driver_id_map(conn, race_id)

    params = {"session_key": session_key}
    if selected_driver_id is not None:
        matches = [number for number, code in num_to_code.items()
                   if code_to_driver_id.get(code) == selected_driver_id]
        if len(matches) != 1:
            raise RuntimeError("Could not match the selected driver to an OpenF1 entry.")
        params["driver_number"] = matches[0]

    r_laps = requests.get(f"{OPENF1_BASE}/laps", params=params, timeout=15)
    if r_laps.status_code != 200:
        raise RuntimeError(f"OpenF1 lap lookup returned HTTP {r_laps.status_code}.")
    all_laps = r_laps.json()
    if not all_laps:
        raise RuntimeError("No laps data found in OpenF1 session.")
    r_stints = requests.get(f"{OPENF1_BASE}/stints", params=params, timeout=10)
    stints_list = r_stints.json() if r_stints.status_code == 200 else []

    # Stint tyre map: (driver_num, lap) -> compound
    stint_map: Dict[tuple[int, int], tuple[str, int]] = {}
    for s in stints_list:
        try:
            d_num = int(s["driver_number"])
            start_l = int(s["lap_start"])
            end_l = int(s["lap_end"] or 999)
            comp = str(s.get("compound") or "UNKNOWN").upper()
            base_age = int(s.get("tyre_age_at_start") or 0)
            for l_num in range(start_l, end_l + 1):
                stint_map[(d_num, l_num)] = (comp, base_age + (l_num - start_l))
        except (ValueError, TypeError):
            continue

    df_all_laps = pd.DataFrame(all_laps)
    df_all_laps["date_start"] = pd.to_datetime(df_all_laps["date_start"], format="ISO8601")
    session_start = df_all_laps["date_start"].min()
    if pd.isna(session_start):
        raise RuntimeError("OpenF1 lap starts are unavailable.")

    driver_numbers = sorted(
        number for number in df_all_laps["driver_number"].dropna().unique().astype(int).tolist()
        if selected_driver_id is None or code_to_driver_id.get(num_to_code.get(number, "")) == selected_driver_id
    )
    logger.info("Downloading telemetry for %d drivers via OpenF1...", len(driver_numbers))

    # 2. Download telemetry in parallel (max 4 concurrent workers to be gentle on OpenF1)
    telemetry_by_driver: Dict[int, tuple[pd.DataFrame, pd.DataFrame]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(_fetch_driver_telemetry, session_key, num, selected_driver_id is None)
            for num in driver_numbers
        ]
        for future in concurrent.futures.as_completed(futures):
            drv_num, df_c, df_l = future.result()
            if not df_c.empty:
                telemetry_by_driver[drv_num] = (df_c, df_l)

    written_files = []
    total_samples = 0
    total_laps_saved = 0
    lap_insert_rows = []

    # 3. Process each driver's samples and save Parquet
    for drv_num, (df_c, df_l) in telemetry_by_driver.items():
        code = num_to_code.get(drv_num)
        driver_id = code_to_driver_id.get(code) if code else None
        if not driver_id:
            continue

        df_c["date"] = pd.to_datetime(df_c["date"], format="ISO8601")
        df_c = df_c.sort_values("date").reset_index(drop=True)

        if not df_l.empty and "date" in df_l.columns:
            df_l["date"] = pd.to_datetime(df_l["date"], format="ISO8601")
            df_l = df_l.sort_values("date").reset_index(drop=True)
            merged = pd.merge_asof(
                df_c, df_l[["date", "x", "y"]], on="date", direction="nearest",
                tolerance=pd.Timedelta(seconds=1),
            )
            merged["x"] = merged["x"].astype(float) / 10.0
            merged["y"] = merged["y"].astype(float) / 10.0
        else:
            merged = df_c.copy()
            merged["x"] = np.nan
            merged["y"] = np.nan

        drv_laps = df_all_laps[df_all_laps["driver_number"] == drv_num].sort_values("lap_number").reset_index(drop=True)
        if drv_laps.empty:
            continue

        lap_frames = []

        for i in range(len(drv_laps)):
            lap_row = drv_laps.iloc[i]
            lap_num = int(lap_row["lap_number"])
            t_start = lap_row["date_start"]
            if pd.isna(t_start):
                continue
            duration = lap_row.get("lap_duration")
            t_end = drv_laps.iloc[i + 1]["date_start"] if i + 1 < len(drv_laps) else pd.NaT
            if pd.isna(t_end) and pd.notna(duration) and duration > 0:
                t_end = t_start + pd.Timedelta(seconds=float(duration))

            sub = merged[(merged["date"] >= t_start) & (merged["date"] < t_end)].copy()
            has_tel = not sub.empty

            if has_tel:
                sub["lap_number"] = lap_num
                dt = (sub["date"] - sub["date"].shift(1)).dt.total_seconds().fillna(0.0)
                step_m = (sub["speed"].astype(float) / 3.6) * dt
                sub["distance"] = step_m.cumsum()
                sub["time"] = (sub["date"] - t_start).dt.total_seconds()
                sub["session_time"] = (sub["date"] - session_start).dt.total_seconds()
                if "drs" not in sub:
                    sub["drs"] = np.nan
                sub["drs_open"] = sub["drs"] >= 10
                sub["gear"] = sub["n_gear"]

                lap_frames.append(sub[PARQUET_COLUMNS])

            # Prepare DuckDB lap metadata row
            lap_dur = float(lap_row["lap_duration"]) if pd.notna(lap_row.get("lap_duration")) else None
            s1 = float(lap_row["duration_sector_1"]) if pd.notna(lap_row.get("duration_sector_1")) else None
            s2 = float(lap_row["duration_sector_2"]) if pd.notna(lap_row.get("duration_sector_2")) else None
            s3 = float(lap_row["duration_sector_3"]) if pd.notna(lap_row.get("duration_sector_3")) else None
            is_pit_out = bool(lap_row.get("is_pit_out_lap", False))
            compound, tyre_life = stint_map.get((drv_num, lap_num), (None, None))

            lap_insert_rows.append((
                f"lap_{race_id}_{driver_id}_{lap_num}",
                race_id,
                driver_id,
                lap_num,
                lap_dur,
                _format_laptime(lap_dur),
                s1,
                s2,
                s3,
                compound,
                tyre_life,
                None,  # position derived in lap chart
                False,
                is_pit_out,
                bool(lap_dur is not None and not is_pit_out),
                has_tel,
            ))

        if lap_frames:
            driver_df = pd.concat(lap_frames, ignore_index=True)
            out_path = write_driver_trace(race_id, driver_id, driver_df)
            written_files.append(str(out_path))
            total_samples += len(driver_df)
            total_laps_saved += len(lap_frames)

    # 4. Insert or update laps table in DuckDB
    if lap_insert_rows:
        with db_session() as conn:
            conn.begin()
            conn.executemany(
                f"INSERT INTO laps ({_LAP_INSERT_COLUMNS}) VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (lap_id) DO NOTHING",
                lap_insert_rows,
            )
            sync_trace_flags(conn, race_id)
            conn.commit()

    summary = {
        "race_id": race_id,
        "drivers": len(written_files),
        "laps": total_laps_saved,
        "samples": total_samples,
        "skipped_laps": 0,
        "files": written_files,
    }
    logger.info(
        "OpenF1 ingestion completed for %s: %d drivers, %d laps, %d samples, %d files",
        race_id, summary["drivers"], summary["laps"], summary["samples"], len(written_files),
    )
    return summary
