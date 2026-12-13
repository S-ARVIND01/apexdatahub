"""Current-season refresh lifecycle and dashboard status."""

import logging
from datetime import datetime, timedelta, timezone
from threading import Event, Lock, Thread

from backend.src.core.config import settings
from backend.src.core.database import db_session, init_db
from backend.src.pipeline.classification_ingest import reconcile_classifications

logger = logging.getLogger(__name__)
_lock = Lock()


def refresh_status():
    with db_session() as conn:
        row = conn.execute(
            "SELECT season_year, status, last_attempt_at, last_success_at, last_success_year FROM season_refresh"
        ).fetchone()
    return dict(zip(("season_year", "status", "last_attempt_at", "last_success_at", "last_success_year"),
                    row or (None, "never_run", None, None, None), strict=True))


def refresh_current_season():
    with _lock:
        started = datetime.now(timezone.utc)
        year = started.year
        with db_session() as conn:
            conn.execute(
                """INSERT INTO season_refresh (id, season_year, status, last_attempt_at) VALUES (1, ?, 'running', ?)
                   ON CONFLICT (id) DO UPDATE SET season_year = excluded.season_year,
                   status = excluded.status, last_attempt_at = excluded.last_attempt_at""", [year, started],
            )
        try:
            counts = reconcile_classifications(year, discover=True, fresh=True)
        except Exception:
            with db_session() as conn:
                conn.execute("UPDATE season_refresh SET status = 'failed' WHERE id = 1")
            raise
        with db_session() as conn:
            conn.execute(
                "UPDATE season_refresh SET status = 'success', last_success_at = ?, last_success_year = ? WHERE id = 1",
                [datetime.now(timezone.utc), year],
            )
        logger.info("Season refresh succeeded for %s: %s", year, counts)
        return counts


def _delay(now, status):
    attempted = status["last_attempt_at"]
    if attempted is None or status["season_year"] != now.year:
        return 0
    hours = settings.SEASON_REFRESH_HOURS if status["status"] == "success" else min(1, settings.SEASON_REFRESH_HOURS)
    return max(0, (attempted + timedelta(hours=hours) - now).total_seconds())


def _schedule(stop):
    while not stop.is_set():
        try:
            delay = _delay(datetime.now(timezone.utc), refresh_status())
            if delay:
                stop.wait(min(delay, 300))
                continue
            if not stop.is_set():
                refresh_current_season()
        except Exception:
            logger.warning("The season refresh loop will retry.", exc_info=True)
            stop.wait(60)


def start_refresh_worker():
    stop = Event()
    Thread(target=_schedule, args=(stop,), name="season-refresh", daemon=True).start()
    return stop


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    print(refresh_current_season())
