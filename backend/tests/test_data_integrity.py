import pandas as pd

from backend.src.core.config import settings
from backend.src.core.database import db_session, init_db
from backend.src.pipeline.telemetry_ingest import sync_trace_flags, write_driver_trace
from backend.src.services.circuit_service import _read_points
from backend.src.services.telemetry_ingest_service import TelemetryIngestManager
from backend.src.services.telemetry_service import _build_trace, _read_samples


def test_coverage_verifies_parquet_and_preserves_other_laps(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "data.duckdb")
    monkeypatch.setattr(settings, "PARQUET_DIR", tmp_path / "parquet")
    init_db()
    race = "2024_test"
    driver = "test_driver"
    with db_session() as conn:
        conn.execute(
            """INSERT INTO races (race_id, season_year, round_number, race_name,
                                  circuit_id, race_date, laps_total)
               VALUES (?, 2024, 1, 'Test GP', 'test', '2024-01-01', 2)""",
            [race],
        )
        conn.execute(
            """INSERT INTO race_results (result_id, race_id, driver_id, constructor_id,
                                         grid_position, finish_position, position_text, laps_completed, status)
               VALUES ('result', ?, ?, 'test', 1, 1, '1', 2, 'Finished')""",
            [race, driver],
        )
        conn.executemany(
            """INSERT INTO laps (lap_id, race_id, driver_id, lap_number, has_telemetry)
               VALUES (?, ?, ?, ?, true)""",
            [("lap1", race, driver, 1), ("lap2", race, driver, 2)],
        )

    assert TelemetryIngestManager.get_status(race)["coverage"] == "metadata_only"

    trace = pd.DataFrame({
        "lap_number": [1, 1], "distance": [0.0, 100.0], "speed": [100.0, 120.0],
        "throttle": [100.0, 100.0], "brake": [0.0, 0.0], "rpm": [8000, 9000],
        "gear": [3, 4], "drs": [0, 0], "drs_open": [False, False], "time": [0.0, 3.0],
        "session_time": [5.0, 8.0], "x": [None, None], "y": [None, None],
    })
    write_driver_trace(race, driver, trace)
    status = TelemetryIngestManager.get_status(race)
    assert (status["coverage"], status["lap_count"], status["position_driver_count"]) == ("partial", 1, 0)

    position_lap = trace.assign(x=[10.0, 100.0], y=[0.0, 50.0])
    write_driver_trace(race, driver, position_lap)
    write_driver_trace(race, driver, position_lap.assign(lap_number=2, session_time=[10.0, 13.0]))
    write_driver_trace(race, driver, trace)
    assert TelemetryIngestManager.get_status(race)["coverage"] == "full_replay"
    assert TelemetryIngestManager.start_ingestion(race, only_if_missing=True)["status"] == "ready"

    with db_session() as conn:
        sync_trace_flags(conn, race)
        assert conn.execute("SELECT count(*) FROM laps WHERE has_telemetry").fetchone()[0] == 2


def test_telemetry_and_circuit_keep_samples_with_missing_drs(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PARQUET_DIR", tmp_path)
    race, driver = "test_race", "test_driver"
    frame = pd.DataFrame({
        "lap_number": [1, 1, 1], "distance": [0.0, 50.0, 100.0],
        "speed": [100.0, 110.0, 120.0], "throttle": [100.0] * 3,
        "brake": [0.0] * 3, "rpm": [8000] * 3, "gear": [3] * 3,
        "drs": [None, 0, 12], "drs_open": [False, False, True],
        "time": [0.0, 1.0, 2.0], "session_time": [0.0, 1.0, 2.0],
        "x": [0.0, 50.0, 100.0], "y": [0.0, 10.0, 20.0],
    })
    write_driver_trace(race, driver, frame)

    samples = _read_samples(race, driver, 1)
    assert [(sample.drs, sample.drs_open) for sample in samples] == [
        (None, None), (0, False), (12, True),
    ]
    assert _build_trace(race, driver, {}, {"lap_number": 1}, samples).drs_open_pct == 50.0
    assert _build_trace(race, driver, {}, {"lap_number": 1}, samples[:1]).drs_open_pct is None
    assert _read_points(race, driver, 1)[0]["drs_open"] is None
