from datetime import datetime, timezone
from threading import Event

import pytest

from backend.src.core.config import settings
from backend.src.core.database import db_session, init_db
from backend.src.services import season_refresh


def test_scheduled_refresh_and_failure_preserve_last_success(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "refresh.duckdb")
    init_db()

    def receive(year, *, discover, fresh):
        assert year == datetime.now(timezone.utc).year
        assert discover and fresh
        with db_session() as conn:
            conn.execute("INSERT INTO seasons (year, total_rounds) VALUES (?, 1)", [year])
        return {"rounds": 1, "race_results": 20, "qualifying_results": 20}

    monkeypatch.setattr(season_refresh, "reconcile_classifications", receive)
    completed = Event()
    refresh = season_refresh.refresh_current_season

    def refresh_and_signal():
        try:
            return refresh()
        finally:
            completed.set()

    monkeypatch.setattr(season_refresh, "refresh_current_season", refresh_and_signal)
    stop = season_refresh.start_refresh_worker()
    try:
        assert completed.wait(5)
        first = season_refresh.refresh_status()
        assert first["status"] == "success"
        assert first["last_success_at"] is not None
        assert season_refresh._delay(datetime.now(timezone.utc), first) > 0
    finally:
        stop.set()

    def fail(*args, **kwargs):
        raise RuntimeError("upstream offline")

    monkeypatch.setattr(season_refresh, "reconcile_classifications", fail)
    with pytest.raises(RuntimeError, match="upstream offline"):
        season_refresh.refresh_current_season()
    failed = season_refresh.refresh_status()
    assert failed["status"] == "failed"
    assert failed["last_success_at"] == first["last_success_at"]
    with db_session() as conn:
        assert conn.execute("SELECT total_rounds FROM seasons").fetchall() == [(1,)]
