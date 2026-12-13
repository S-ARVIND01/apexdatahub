import logging
from typing import Optional
import fastf1
from backend.src.core.config import settings

logger = logging.getLogger(__name__)

def enable_fastf1_cache() -> None:
    """Configures FastF1 disk caching directory."""
    cache_path = str(settings.CACHE_DIR)
    try:
        fastf1.Cache.enable_cache(cache_path)
        logger.info(f"FastF1 cache enabled at {cache_path}")
    except Exception as e:
        logger.warning(f"Could not enable FastF1 cache: {e}")

def get_fastf1_race_session(
    year: int,
    race_name_or_round: str | int,
    telemetry: bool = False,
    weather: bool = True,
    laps: bool = True,
):
    """
    Retrieves a FastF1 race session with caching enabled.

    ``telemetry`` defaults to ``False`` to keep the lightweight metadata path
    unchanged.  Pass ``telemetry=True`` (e.g. from the telemetry ingestion
    pipeline) when per-sample car/position data is required.
    """
    enable_fastf1_cache()
    session = fastf1.get_session(year, race_name_or_round, 'R')
    try:
        session.load(laps=laps, telemetry=telemetry, weather=weather)
    except Exception as exc:
        logger.warning("FastF1 session.load failed (laps=%s): %s. Retrying without laps...", laps, exc)
        try:
            session.load(laps=False, telemetry=False, weather=False)
        except Exception as fallback_exc:
            logger.error("FastF1 fallback session.load also failed: %s", fallback_exc)
    return session
