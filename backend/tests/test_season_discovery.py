from datetime import date, timedelta

import pandas as pd

from backend.src.core.config import settings
from backend.src.core.database import db_session, init_db
from backend.src.pipeline.classification_ingest import _driver_key, _identity, _import_calendar, _replace_standings


def test_calendar_discovery_updates_in_place_and_preserves_completed_round(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "calendar.duckdb")
    init_db()
    upcoming = pd.Timestamp(date.today() + timedelta(days=10))
    event = {"round": 1, "raceDate": upcoming, "raceName": "Example Grand Prix",
             "circuitId": "example", "circuitName": "Example Circuit", "country": "Country", "locality": "City"}
    with db_session() as conn:
        [(round_number, race_id)] = _import_calendar(conn, upcoming.year, [event], {})
        assert round_number == 1
        assert conn.execute("SELECT status, laps_total FROM races").fetchone() == ("SCHEDULED", 0)
        conn.execute("UPDATE races SET winner_driver_id = 'winner', laps_total = 54 WHERE race_id = ?", [race_id])
        assert _import_calendar(conn, upcoming.year, [{**event, "round": 2}], {}) == [(2, race_id)]
        assert conn.execute("SELECT status, laps_total FROM races").fetchall() == [("COMPLETED", 54)]


def test_calendar_keeps_distinct_rounds_at_same_circuit(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "repeat-circuit.duckdb")
    init_db()
    event = {"round": 4, "raceDate": pd.Timestamp("2020-08-02"), "raceName": "British Grand Prix",
             "circuitId": "silverstone", "circuitName": "Silverstone", "country": "UK", "locality": "Silverstone"}
    schedule = [event, {**event, "round": 5, "raceDate": pd.Timestamp("2020-08-09"),
                        "raceName": "70th Anniversary Grand Prix"}]
    with db_session() as conn:
        first = _import_calendar(conn, 2020, schedule, {4, 5})
        assert first == _import_calendar(conn, 2020, schedule, {4, 5})
        assert len({race_id for _, race_id in first}) == 2


def test_historical_driver_can_share_a_modern_driver_code(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "driver-identities.duckdb")
    init_db()
    lookup = {_driver_key("MSC", "Mick", "Schumacher"): "mick_schumacher"}
    teams = set()
    entry = {"driverId": "michael_schumacher", "driverCode": "MSC",
             "givenName": "Michael", "familyName": "Schumacher", "driverNationality": "German",
             "constructorId": "mercedes", "constructorName": "Mercedes", "constructorNationality": "German"}
    with db_session() as conn:
        assert _identity(conn, entry, lookup, teams, 2010)[0] == "michael_schumacher"
        assert _identity(conn, entry, lookup, teams, 2011)[0] == "michael_schumacher"


def test_unranked_source_entries_do_not_create_standings(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "unranked.duckdb")
    init_db()
    with db_session() as conn:
        assert _replace_standings(conn, 2014, [{"position": float("nan")}], [], {}, set()) == (None, None)
        assert conn.execute("SELECT count(*) FROM driver_standings").fetchone() == (0,)
