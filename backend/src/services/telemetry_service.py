"""
Phase 5 - Telemetry data access.

Reads lap metadata from DuckDB (``laps`` table) and per-sample channels from the
Parquet store written by ``backend.src.pipeline.telemetry_ingest``.  A single
driver/lap request only opens that driver's Parquet file.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.src.core.config import settings
from backend.src.core.database import db_session
from backend.src.schemas.f1_schemas import (
    TelemetryComparisonOut,
    TelemetryDriverOut,
    TelemetryLapListOut,
    TelemetryLapOut,
    TelemetrySampleOut,
    TelemetryTraceOut,
)
from backend.src.services._row_builders import col_map


# ---------------------------------------------------------------------------
# Storage location (shared with the ingestion pipeline)
# ---------------------------------------------------------------------------

def telemetry_parquet_path(race_id: str, driver_id: str) -> Path:
    """Path of the Parquet part-file holding one driver's telemetry for a race."""
    return settings.PARQUET_DIR / "telemetry" / f"race_id={race_id}" / f"driver_id={driver_id}.parquet"


@lru_cache(maxsize=256)
def _inspect_file(path: Path, modified_ns: int, size: int):
    """Inspect the small set of columns needed to establish lap availability."""
    import numpy as np
    import pyarrow.parquet as pq
    from pyarrow import ArrowException

    try:
        file = pq.ParquetFile(path)
        required = {"lap_number", "distance", "speed", "throttle", "brake", "rpm",
                    "gear", "drs", "drs_open", "time"}
        if not required.issubset(file.schema_arrow.names):
            return frozenset(), frozenset()
        position_columns = ["session_time", "x", "y"]
        has_position = set(position_columns).issubset(file.schema_arrow.names)
        columns = ["lap_number", "distance", "speed"]
        frame = file.read(columns=columns + (position_columns if has_position else [])).to_pandas()
        trace = frame.loc[np.isfinite(frame["distance"]) & np.isfinite(frame["speed"])]
        trace_counts = trace.groupby("lap_number")["distance"].nunique()
        trace_laps = frozenset(trace_counts.index[trace_counts >= 2])
        if not has_position:
            return trace_laps, frozenset()
        coordinates = trace[position_columns].to_numpy(dtype=float, na_value=np.nan)
        position = trace.loc[np.isfinite(coordinates).all(axis=1)]
        position_counts = position.groupby("lap_number")[position_columns].nunique()
        moving = (position_counts["x"] > 1) | (position_counts["y"] > 1)
        return trace_laps, frozenset(position_counts.index[moving & (position_counts["session_time"] > 1)])
    except (OSError, ArrowException, ValueError, TypeError):
        return frozenset(), frozenset()


def stored_laps(race_id: str, driver_id: str):
    path = telemetry_parquet_path(race_id, driver_id)
    try:
        stat = path.stat()
    except OSError:
        return frozenset(), frozenset()
    return _inspect_file(path, stat.st_mtime_ns, stat.st_size)


def race_coverage(conn, race_id: str):
    metadata = {}
    for driver_id, lap in conn.execute(
        "SELECT driver_id, lap_number FROM laps WHERE race_id = ?", [race_id],
    ).fetchall():
        metadata.setdefault(driver_id, set()).add(lap)

    traces, positions = {}, {}
    for driver_id, laps in metadata.items():
        trace_laps, position_laps = stored_laps(race_id, driver_id)
        if laps & trace_laps:
            traces[driver_id] = laps & trace_laps
        if laps & position_laps:
            positions[driver_id] = laps & position_laps

    classified = conn.execute(
        """SELECT driver_id, laps_completed FROM race_results
           WHERE race_id = ? AND laps_completed > 0""",
        [race_id],
    ).fetchall()
    replay_ready = bool(classified) and all(
        set(range(1, laps + 1)).issubset(positions.get(driver_id, ()))
        for driver_id, laps in classified
    )
    return metadata, traces, positions, replay_ready


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

def _race_exists(conn, race_id: str) -> bool:
    return conn.execute("SELECT 1 FROM races WHERE race_id = ? LIMIT 1", [race_id]).fetchone() is not None


def _fetch_identity(conn, driver_id: str) -> Optional[Dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT d.driver_id, d.code, d.full_name, c.constructor_id, c.color_hex
        FROM drivers d
        LEFT JOIN constructors c ON d.team_id = c.constructor_id
        WHERE d.driver_id = ?
        """,
        [driver_id],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return {name: raw[idx] for name, idx in columns.items()}


def _fetch_lap_meta(conn, race_id: str, driver_id: str, lap_number: int) -> Optional[Dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT lap_number, lap_time_sec, lap_time_str, compound, tyre_life,
               position, is_valid, has_telemetry
        FROM laps
        WHERE race_id = ? AND driver_id = ? AND lap_number = ?
        """,
        [race_id, driver_id, int(lap_number)],
    )
    columns = col_map(cursor)
    raw = cursor.fetchone()
    if raw is None:
        return None
    return {name: raw[idx] for name, idx in columns.items()}


def _read_samples(race_id: str, driver_id: str, lap_number: int) -> List[TelemetrySampleOut]:
    """Read a single lap's samples from that driver's Parquet file."""
    path = telemetry_parquet_path(race_id, driver_id)
    if not path.exists():
        return []

    import pandas as pd  # local import keeps API start-up lean

    try:
        frame = pd.read_parquet(path, filters=[("lap_number", "==", int(lap_number))], engine="pyarrow")
    except Exception:
        frame = pd.read_parquet(path, engine="pyarrow")
        frame = frame[frame["lap_number"] == int(lap_number)]

    if frame is None or frame.empty:
        return []

    frame = frame.sort_values("distance")
    return [
        TelemetrySampleOut(
            distance=float(row.distance),
            speed=float(row.speed),
            throttle=float(row.throttle),
            brake=float(row.brake),
            rpm=float(row.rpm),
            gear=int(row.gear),
            drs=int(row.drs) if pd.notna(row.drs) else None,
            drs_open=bool(row.drs_open) if pd.notna(row.drs) and pd.notna(row.drs_open) else None,
            time=float(row.time),
        )
        for row in frame.itertuples()
    ]


def _build_trace(
    race_id: str,
    driver_id: str,
    identity: Dict[str, Any],
    lap_meta: Dict[str, Any],
    samples: List[TelemetrySampleOut],
) -> TelemetryTraceOut:
    max_speed = max(sample.speed for sample in samples)
    known_drs = [sample.drs_open for sample in samples if sample.drs_open is not None]
    return TelemetryTraceOut(
        race_id=race_id,
        driver_id=driver_id,
        driver_code=identity.get("code") or "",
        driver_name=identity.get("full_name") or "",
        constructor_id=identity.get("constructor_id") or "",
        team_color=identity.get("color_hex") or "#CCCCCC",
        lap_number=int(lap_meta["lap_number"]),
        lap_time_sec=lap_meta.get("lap_time_sec"),
        lap_time_str=lap_meta.get("lap_time_str"),
        compound=lap_meta.get("compound"),
        distance_unit="m",
        lap_distance=round(samples[-1].distance, 1),
        max_speed=round(max_speed, 1),
        drs_open_pct=round(sum(known_drs) / len(known_drs) * 100, 1) if known_drs else None,
        samples=samples,
    )


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class TelemetryService:
    """Lap-level telemetry queries."""

    @staticmethod
    def list_drivers(race_id: str, position: bool = False, include_classified: bool = False) -> Optional[List[TelemetryDriverOut]]:
        """Drivers with ingested telemetry for a race (``None`` = unknown race)."""
        with db_session() as conn:
            if not _race_exists(conn, race_id):
                return None
            if include_classified:
                cursor = conn.execute(
                    """SELECT d.driver_id, d.code, d.full_name, c.constructor_id, c.color_hex
                       FROM race_results r JOIN drivers d USING (driver_id)
                       LEFT JOIN constructors c ON r.constructor_id = c.constructor_id
                       WHERE r.race_id = ? AND r.laps_completed > 0
                       ORDER BY r.finish_position NULLS LAST, d.code""",
                    [race_id],
                )
                available = None
            else:
                _, traces, positions, _ = race_coverage(conn, race_id)
                available = positions if position else traces
                cursor = conn.execute(
                    """SELECT DISTINCT d.driver_id, d.code, d.full_name, c.constructor_id, c.color_hex
                       FROM laps l JOIN drivers d USING (driver_id)
                       LEFT JOIN constructors c ON d.team_id = c.constructor_id
                       WHERE l.race_id = ? ORDER BY d.code""",
                    [race_id],
                )
            columns = col_map(cursor)
            return [
                TelemetryDriverOut(
                    driver_id=raw[columns["driver_id"]],
                    driver_code=raw[columns["code"]] or "",
                    driver_name=raw[columns["full_name"]] or "",
                    constructor_id=raw[columns["constructor_id"]] or "",
                    team_color=raw[columns["color_hex"]] or "#CCCCCC",
                )
                for raw in cursor.fetchall()
                if available is None or raw[columns["driver_id"]] in available
            ]

    @staticmethod
    def list_laps(race_id: str, driver_id: str, position: bool = False) -> Optional[TelemetryLapListOut]:
        """Selectable laps for one driver (``None`` = unknown race/driver/laps)."""
        with db_session() as conn:
            if not _race_exists(conn, race_id):
                return None

            identity = _fetch_identity(conn, driver_id)
            if identity is None:
                return None

            race_row = conn.execute(
                "SELECT laps_total FROM races WHERE race_id = ? LIMIT 1", [race_id]
            ).fetchone()
            total_laps = int(race_row[0]) if race_row else 0

            cursor = conn.execute(
                """
                SELECT lap_number, lap_time_sec, lap_time_str, compound, tyre_life,
                       position, is_valid, has_telemetry
                FROM laps
                WHERE race_id = ? AND driver_id = ?
                ORDER BY lap_number ASC
                """,
                [race_id, driver_id],
            )
            columns = col_map(cursor)
            available_laps = stored_laps(race_id, driver_id)[int(position)]
            laps = [
                TelemetryLapOut(
                    lap_number=raw[columns["lap_number"]],
                    lap_time_sec=raw[columns["lap_time_sec"]],
                    lap_time_str=raw[columns["lap_time_str"]],
                    compound=raw[columns["compound"]],
                    tyre_life=raw[columns["tyre_life"]],
                    position=raw[columns["position"]],
                    is_valid=bool(raw[columns["is_valid"]]),
                    has_telemetry=raw[columns["lap_number"]] in available_laps,
                )
                for raw in cursor.fetchall()
            ]
            if not laps:
                return None

            return TelemetryLapListOut(
                race_id=race_id,
                driver_id=driver_id,
                driver_code=identity.get("code") or "",
                driver_name=identity.get("full_name") or "",
                constructor_id=identity.get("constructor_id") or "",
                team_color=identity.get("color_hex") or "#CCCCCC",
                total_laps=total_laps,
                laps=laps,
            )

    @staticmethod
    def get_trace(race_id: str, driver_id: str, lap_number: int) -> Optional[TelemetryTraceOut]:
        """Full telemetry trace for one driver on one lap (``None`` when absent)."""
        with db_session() as conn:
            if not _race_exists(conn, race_id):
                return None
            lap_meta = _fetch_lap_meta(conn, race_id, driver_id, lap_number)
            if lap_meta is None:
                return None
            identity = _fetch_identity(conn, driver_id)
            if identity is None:
                return None

        samples = _read_samples(race_id, driver_id, lap_number)
        if len(samples) < 2:
            return None
        return _build_trace(race_id, driver_id, identity, lap_meta, samples)

    @staticmethod
    def get_comparison(
        race_id: str,
        driver_a: str,
        lap_a: int,
        driver_b: str,
        lap_b: int,
    ) -> Optional[TelemetryComparisonOut]:
        """Two traces in one payload for synchronized comparison."""
        trace_a = TelemetryService.get_trace(race_id, driver_a, lap_a)
        if trace_a is None:
            return None
        trace_b = TelemetryService.get_trace(race_id, driver_b, lap_b)
        if trace_b is None:
            return None
        return TelemetryComparisonOut(race_id=race_id, driver_a=trace_a, driver_b=trace_b)
