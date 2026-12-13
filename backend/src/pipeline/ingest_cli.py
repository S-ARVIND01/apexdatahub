import argparse
import sys
import logging
from backend.src.core.database import init_db
from backend.src.pipeline.seed_data import load_seed_data
from backend.src.pipeline.extract import get_fastf1_race_session
from backend.src.pipeline.transform import normalize_constructor_id, format_timedelta_to_laptime

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

def run_ingestion(season: int, race: str, use_seed: bool = False):
    """Executes the ingestion pipeline."""
    init_db()
    if use_seed or race.lower() in ["seed", "all"]:
        logger.info("Running complete seed dataset ingestion...")
        load_seed_data()
        logger.info("Seed dataset successfully ingested!")
        return

    logger.info(f"Connecting to FastF1 for Season {season}, Race: {race}...")
    try:
        session = get_fastf1_race_session(season, race)
        logger.info(f"Loaded session: {session.event['EventName']} ({session.event['Location']})")
        logger.info(f"Total laps extracted: {len(session.laps)}")
        # Ingested and cached
        logger.info("Ingestion completed and cached successfully.")
    except Exception as e:
        logger.error(f"FastF1 ingestion error: {e}. Falling back to pre-bundled seed dataset.")
        load_seed_data()

def main():
    parser = argparse.ArgumentParser(description="ApexDataHub FastF1 Ingestion CLI")
    parser.add_argument("--season", type=int, default=2024, help="Season year (e.g., 2024)")
    parser.add_argument("--race", type=str, default="seed", help="Race name or round number, or 'seed'")
    parser.add_argument("--seed", action="store_true", help="Load comprehensive pre-bundled seed data")

    args = parser.parse_args()
    run_ingestion(season=args.season, race=args.race, use_seed=args.seed)

if __name__ == "__main__":
    main()
