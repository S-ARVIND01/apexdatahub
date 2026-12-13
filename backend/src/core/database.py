import duckdb
from contextlib import contextmanager
from typing import Generator
from backend.src.core.config import settings

def get_db_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(settings.DB_PATH))

@contextmanager
def db_session() -> Generator[duckdb.DuckDBPyConnection, None, None]:
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()

def init_db() -> None:
    """Initializes the DuckDB schema."""
    with db_session() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS season_refresh (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                season_year INTEGER NOT NULL,
                status VARCHAR NOT NULL,
                last_attempt_at TIMESTAMPTZ NOT NULL,
                last_success_at TIMESTAMPTZ,
                last_success_year INTEGER
            );

            CREATE TABLE IF NOT EXISTS seasons (
                year INTEGER PRIMARY KEY,
                total_rounds INTEGER,
                champion_driver_id VARCHAR,
                champion_constructor_id VARCHAR,
                is_active BOOLEAN DEFAULT false
            );

            CREATE TABLE IF NOT EXISTS circuits (
                circuit_id VARCHAR PRIMARY KEY,
                circuit_name VARCHAR NOT NULL,
                country VARCHAR NOT NULL,
                city VARCHAR NOT NULL,
                length_km DOUBLE,
                corners INTEGER,
                drs_zones INTEGER,
                lap_record_time VARCHAR,
                lap_record_driver VARCHAR,
                lap_record_year INTEGER
            );

            CREATE TABLE IF NOT EXISTS constructors (
                constructor_id VARCHAR PRIMARY KEY,
                name VARCHAR NOT NULL,
                full_name VARCHAR NOT NULL,
                nationality VARCHAR NOT NULL,
                color_hex VARCHAR(7) NOT NULL,
                secondary_color_hex VARCHAR(7)
            );

            CREATE TABLE IF NOT EXISTS drivers (
                driver_id VARCHAR PRIMARY KEY,
                driver_number INTEGER,
                code VARCHAR(3) NOT NULL,
                first_name VARCHAR NOT NULL,
                last_name VARCHAR NOT NULL,
                full_name VARCHAR NOT NULL,
                nationality VARCHAR NOT NULL,
                country_code VARCHAR(3),
                permanent_number INTEGER,
                team_id VARCHAR
            );

            CREATE TABLE IF NOT EXISTS races (
                race_id VARCHAR PRIMARY KEY,
                season_year INTEGER NOT NULL,
                round_number INTEGER NOT NULL,
                race_name VARCHAR NOT NULL,
                circuit_id VARCHAR NOT NULL,
                race_date VARCHAR NOT NULL,
                laps_total INTEGER NOT NULL,
                winner_driver_id VARCHAR,
                winner_constructor_id VARCHAR,
                fastest_lap_driver_id VARCHAR,
                fastest_lap_time VARCHAR,
                pole_driver_id VARCHAR,
                pole_lap_time VARCHAR,
                weather_summary VARCHAR,
                status VARCHAR DEFAULT 'COMPLETED'
            );

            CREATE TABLE IF NOT EXISTS race_results (
                result_id VARCHAR PRIMARY KEY,
                race_id VARCHAR NOT NULL,
                driver_id VARCHAR NOT NULL,
                constructor_id VARCHAR NOT NULL,
                grid_position INTEGER NOT NULL,
                finish_position INTEGER,
                position_text VARCHAR NOT NULL,
                points DOUBLE NOT NULL DEFAULT 0.0,
                laps_completed INTEGER NOT NULL,
                status VARCHAR NOT NULL,
                time_millis BIGINT,
                time_string VARCHAR,
                gap_to_leader VARCHAR,
                interval_gap VARCHAR,
                fastest_lap_rank INTEGER,
                fastest_lap_time VARCHAR,
                fastest_lap_speed DOUBLE,
                pit_stops_count INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS race_sessions (
                race_id VARCHAR NOT NULL,
                session_type VARCHAR NOT NULL CHECK (session_type IN ('R', 'Q')),
                source VARCHAR NOT NULL,
                result_count INTEGER NOT NULL,
                PRIMARY KEY (race_id, session_type)
            );

            CREATE TABLE IF NOT EXISTS qualifying_results (
                race_id VARCHAR NOT NULL,
                driver_id VARCHAR NOT NULL,
                constructor_id VARCHAR NOT NULL,
                position INTEGER NOT NULL,
                q1_seconds DOUBLE,
                q2_seconds DOUBLE,
                q3_seconds DOUBLE,
                PRIMARY KEY (race_id, driver_id)
            );

            CREATE TABLE IF NOT EXISTS driver_standings (
                id VARCHAR PRIMARY KEY,
                season_year INTEGER NOT NULL,
                driver_id VARCHAR NOT NULL,
                constructor_id VARCHAR NOT NULL,
                position INTEGER NOT NULL,
                points DOUBLE NOT NULL,
                wins INTEGER NOT NULL DEFAULT 0,
                podiums INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS constructor_standings (
                id VARCHAR PRIMARY KEY,
                season_year INTEGER NOT NULL,
                constructor_id VARCHAR NOT NULL,
                position INTEGER NOT NULL,
                points DOUBLE NOT NULL,
                wins INTEGER NOT NULL DEFAULT 0,
                podiums INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS race_stints (
                stint_id VARCHAR PRIMARY KEY,
                race_id VARCHAR NOT NULL,
                driver_id VARCHAR NOT NULL,
                stint_number INTEGER NOT NULL,
                compound VARCHAR NOT NULL,
                start_lap INTEGER NOT NULL,
                end_lap INTEGER NOT NULL,
                total_laps INTEGER NOT NULL,
                tyre_age_at_start INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS pit_stops (
                pit_stop_id VARCHAR PRIMARY KEY,
                race_id VARCHAR NOT NULL,
                driver_id VARCHAR NOT NULL,
                stop_number INTEGER NOT NULL,
                lap INTEGER NOT NULL,
                pit_time_duration_sec DOUBLE,
                stop_duration_sec DOUBLE,
                stint_compound_before VARCHAR,
                stint_compound_after VARCHAR
            );

            CREATE TABLE IF NOT EXISTS weather_records (
                record_id VARCHAR PRIMARY KEY,
                race_id VARCHAR NOT NULL,
                session_type VARCHAR NOT NULL,
                air_temp_celsius DOUBLE,
                track_temp_celsius DOUBLE,
                humidity_percent DOUBLE,
                pressure_mbar DOUBLE,
                wind_speed_ms DOUBLE,
                wind_direction_deg INTEGER,
                rainfall BOOLEAN DEFAULT false
            );

            CREATE TABLE IF NOT EXISTS laps (
                lap_id VARCHAR PRIMARY KEY,
                race_id VARCHAR NOT NULL,
                driver_id VARCHAR NOT NULL,
                lap_number INTEGER NOT NULL,
                lap_time_sec DOUBLE,
                lap_time_str VARCHAR,
                sector_1_sec DOUBLE,
                sector_2_sec DOUBLE,
                sector_3_sec DOUBLE,
                compound VARCHAR,
                tyre_life INTEGER,
                position INTEGER,
                pit_in BOOLEAN DEFAULT false,
                pit_out BOOLEAN DEFAULT false,
                is_valid BOOLEAN DEFAULT true,
                has_telemetry BOOLEAN DEFAULT false
            );
        """)
