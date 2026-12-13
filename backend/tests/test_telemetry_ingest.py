from contextlib import nullcontext
from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock, PropertyMock

import pandas as pd
from fastf1.exceptions import DataNotLoadedError

from backend.src.pipeline import openf1_ingest, telemetry_ingest


def test_missing_fastf1_laps_reaches_openf1(monkeypatch):
    session = Mock()
    session.event = {"RoundNumber": 23, "Location": "Yas Marina"}
    session.date = pd.Timestamp("2026-12-06T13:00:00Z")
    type(session).laps = PropertyMock(side_effect=DataNotLoadedError)
    type(session).results = PropertyMock(side_effect=DataNotLoadedError)
    monkeypatch.setattr(telemetry_ingest, "get_fastf1_race_session", lambda *args, **kwargs: session)
    monkeypatch.setattr(telemetry_ingest, "init_db", lambda: None)
    connection = Mock()
    connection.execute.return_value.fetchone.return_value = ("2026_23_yas_marina",)
    monkeypatch.setattr(telemetry_ingest, "db_session", lambda: nullcontext(connection))
    monkeypatch.setattr(telemetry_ingest, "_driver_id_map", lambda *_: {})
    fallback = Mock(return_value={"samples": 500})
    monkeypatch.setattr(openf1_ingest, "ingest_openf1_telemetry", fallback)

    assert telemetry_ingest.ingest_race_telemetry(2026, 23, all_drivers=True) == {"samples": 500}
    fallback.assert_called_once_with(2026, date(2026, 12, 6), "2026_23_yas_marina")


def test_openf1_session_matches_date_in_unsorted_response(monkeypatch):
    sessions = [
        {"session_key": 11436, "date_start": "2026-12-06T13:00:00+00:00"},
        {"session_key": 11400, "date_start": "2026-11-29T16:00:00+00:00"},
    ]
    response = SimpleNamespace(status_code=200, json=lambda: sessions)
    monkeypatch.setattr(openf1_ingest.requests, "get", lambda *args, **kwargs: response)

    assert openf1_ingest.find_openf1_session(2026, date(2026, 12, 6)) == 11436
    assert openf1_ingest.find_openf1_session(2026, date(2026, 12, 13)) is None
