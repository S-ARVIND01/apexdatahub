"""Create a tiny synthetic replay in an isolated smoke-test database."""

import os
from pathlib import Path

import numpy as np
import pandas as pd

from backend.src.core.database import db_session
from backend.src.pipeline.seed_data import load_seed_data
from backend.src.pipeline.telemetry_ingest import sync_trace_flags, write_driver_trace

RACE_ID = "2024_99_replay_fixture"


def seed():
    if not os.environ.get("DB_PATH") or not os.environ.get("PARQUET_DIR"):
        raise RuntimeError("Set explicit DB_PATH and PARQUET_DIR for the smoke-test fixture.")
    if Path(os.environ["DB_PATH"]).exists() or any(Path(os.environ["PARQUET_DIR"]).iterdir()):
        raise RuntimeError("The smoke-test database and Parquet directory must start empty.")
    load_seed_data()
    with db_session() as conn:
        conn.execute(
            """INSERT INTO races (race_id, season_year, round_number, race_name, circuit_id, race_date,
                                  laps_total, winner_driver_id, winner_constructor_id)
               VALUES (?, 2024, 99, 'Synthetic Replay Grand Prix', 'monza', '2024-12-31', 2, 'charles_leclerc', 'ferrari')""",
            [RACE_ID],
        )
        for index, (driver, team) in enumerate(
            (("charles_leclerc", "ferrari"), ("lando_norris", "mclaren")), start=1,
        ):
            conn.execute(
                """INSERT INTO race_results (result_id, race_id, driver_id, constructor_id,
                                             grid_position, finish_position, position_text, laps_completed, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 2, 'Finished')""",
                [f"fixture_{driver}", RACE_ID, driver, team, index, index, str(index)],
            )
            samples = []
            # The replay engine needs 300 centreline samples on its 8 m grid.
            radius_metres = 450
            for lap in (1, 2):
                elapsed = np.arange(0, 90, 0.25)
                angle = elapsed / 90 * 2 * np.pi
                conn.execute(
                    """INSERT INTO laps (lap_id, race_id, driver_id, lap_number, lap_time_sec, compound, is_valid)
                       VALUES (?, ?, ?, ?, ?, 'MEDIUM', TRUE)""",
                    [f"fixture_{driver}_{lap}", RACE_ID, driver, lap, 91 - lap],
                )
                samples.append(pd.DataFrame({
                    "lap_number": lap, "distance": angle * radius_metres, "speed": 113.1,
                    "throttle": 70.0, "brake": 0.0, "rpm": 8500, "gear": 4, "drs": 0,
                    "drs_open": False, "time": elapsed,
                    "session_time": elapsed + (lap - 1) * 90 + (index - 1) * 0.75,
                    "x": radius_metres * np.cos(angle), "y": radius_metres * np.sin(angle),
                }))
            write_driver_trace(RACE_ID, driver, pd.concat(samples, ignore_index=True))
        sync_trace_flags(conn, RACE_ID)


if __name__ == "__main__":
    seed()
