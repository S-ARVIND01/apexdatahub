"""
Background job runner and status manager for on-demand race telemetry ingestion.
"""
from __future__ import annotations

import logging
import threading
from datetime import date, datetime
from typing import Any, Dict, Optional

from backend.src.core.database import db_session
from backend.src.pipeline.openf1_ingest import ingest_openf1_telemetry
from backend.src.pipeline.telemetry_ingest import ingest_race_telemetry
from backend.src.services.telemetry_service import race_coverage, stored_laps

logger = logging.getLogger(__name__)


class TelemetryIngestManager:
    _lock = threading.RLock()
    _jobs: dict[tuple[str, str | None], Dict[str, Any]] = {}
    _race_locks: dict[str, threading.Lock] = {}

    @classmethod
    def get_status(cls, race_id: str, driver_id: str | None = None) -> Dict[str, Any]:
        with cls._lock:
            job = cls._jobs.get((race_id, driver_id))

        with db_session() as conn:
            exists = conn.execute("SELECT 1 FROM races WHERE race_id = ?", [race_id]).fetchone()
            if driver_id is None:
                metadata, traces, positions, replay_ready = race_coverage(conn, race_id)
            else:
                laps = {lap for (lap,) in conn.execute(
                    "SELECT lap_number FROM laps WHERE race_id = ? AND driver_id = ?",
                    [race_id, driver_id],
                ).fetchall()}
                trace_laps, position_laps = stored_laps(race_id, driver_id)
                metadata = {driver_id: laps} if laps else {}
                traces = {driver_id: laps & trace_laps} if laps & trace_laps else {}
                positions = {driver_id: laps & position_laps} if laps & position_laps else {}
                replay_ready = False

        lap_count = sum(map(len, traces.values()))
        coverage = ("full_replay" if replay_ready else "partial" if traces
                    else "metadata_only" if metadata else "none")
        status = "ready" if traces else "not_ingested"
        if not exists:
            status = "not_found"
            message = f"Race '{race_id}' not found."
        elif traces:
            message = f"Stored traces: {len(traces)} drivers, {lap_count} laps."
            if not replay_ready:
                message += " Full-race position coverage is incomplete."
        elif metadata:
            message = "Lap metadata is stored. No usable telemetry traces are available."
        else:
            message = "Telemetry has not been ingested for this race."

        error = None
        if job and job["status"] in ("running", "failed"):
            status, message, error = job["status"], job["message"], job["error"]
        return {
            "race_id": race_id,
            "is_ingested": bool(traces),
            "driver_count": len(traces),
            "lap_count": lap_count,
            "position_driver_count": len(positions),
            "coverage": coverage,
            "status": status,
            "message": message,
            "error": error,
        }

    @classmethod
    def start_ingestion(cls, race_id: str, *, only_if_missing: bool = False, driver_id: str | None = None) -> Dict[str, Any]:
        key = (race_id, driver_id)
        with cls._lock:
            existing_job = cls._jobs.get(key)
            if existing_job and existing_job.get("status") == "running":
                return cls.get_status(race_id, driver_id)

            if only_if_missing or driver_id is not None:
                status = cls.get_status(race_id, driver_id)
                if status["is_ingested"] or status["status"] == "not_found":
                    return status

            with db_session() as conn:
                race_row = conn.execute(
                    "SELECT season_year, round_number, race_name, race_date FROM races WHERE race_id = ?",
                    [race_id],
                ).fetchone()
                driver_row = None
                if driver_id is not None:
                    driver_row = conn.execute(
                        """SELECT d.code FROM race_results r JOIN drivers d USING (driver_id)
                           WHERE r.race_id = ? AND r.driver_id = ? AND r.laps_completed > 0""",
                        [race_id, driver_id],
                    ).fetchone()

            if not race_row or (driver_id is not None and driver_row is None):
                return {
                    "race_id": race_id,
                    "is_ingested": False,
                    "driver_count": 0,
                    "lap_count": 0,
                    "status": "not_found",
                    "message": "Race or driver result not found.",
                    "error": "Race or driver result not found.",
                }

            season_year, round_number, race_name, race_date = race_row
            race_lock = cls._race_locks.setdefault(race_id, threading.Lock())
            cls._jobs[key] = {
                "race_id": race_id,
                "status": "running",
                "message": f"Ingesting telemetry for {race_name} ({season_year} R{round_number})...",
                "error": None,
                "started_at": datetime.now().isoformat(),
            }

        thread = threading.Thread(
            target=cls._run_worker,
            args=(key, race_lock, season_year, round_number, race_date, driver_row[0] if driver_row else None),
            daemon=True,
        )
        thread.start()

        return cls.get_status(race_id, driver_id)

    @classmethod
    def _run_worker(cls, key, race_lock, season_year, round_number, race_date, driver_code):
        race_id, driver_id = key
        try:
            # Full and driver jobs can share Parquet files and update the same race rows.
            with race_lock:
                if driver_id is None:
                    summary = ingest_race_telemetry(season=season_year, race=round_number, all_drivers=True)
                elif cls.get_status(race_id, driver_id)["is_ingested"]:
                    summary = None
                else:
                    summary = cls._ingest_driver(season_year, round_number, race_date, race_id, driver_id, driver_code)
                if driver_id is not None and not cls.get_status(race_id, driver_id)["is_ingested"]:
                    raise RuntimeError("No usable telemetry is available for this driver.")
            if summary is not None and (not summary["drivers"] or not summary["samples"]):
                raise RuntimeError(
                    "The data sources returned no new usable telemetry samples for this race."
                )
            with cls._lock:
                cls._jobs[key] = {
                    "race_id": race_id,
                    "status": "completed",
                    "message": "Telemetry is ready.",
                    "error": None,
                    "completed_at": datetime.now().isoformat(),
                }
            logger.info("Telemetry ingestion completed for %s", race_id)
        except Exception as exc:
            logger.exception("Telemetry ingestion failed for %s: %s", race_id, exc)
            with cls._lock:
                cls._jobs[key] = {
                    "race_id": race_id,
                    "status": "failed",
                    "message": f"Ingestion error: {exc}",
                    "error": str(exc),
                    "completed_at": datetime.now().isoformat(),
                }


    @staticmethod
    def _ingest_driver(season, round_number, race_date, race_id, driver_id, driver_code):
        if season >= 2023:
            try:
                summary = ingest_openf1_telemetry(
                    season, date.fromisoformat(race_date[:10]), race_id, selected_driver_id=driver_id,
                )
                if summary["samples"]:
                    return summary
            except Exception as exc:
                logger.warning("OpenF1 driver download failed for %s %s: %s", race_id, driver_id, exc)

        return ingest_race_telemetry(season=season, race=round_number, drivers=[driver_code])
