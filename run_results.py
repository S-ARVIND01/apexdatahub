"""
Season race-results ingestion launcher for ApexDataHub (Phase 7).

Usage (from the project root):

    python run_results.py --season 2024                       # fill missing rounds
    python run_results.py --season 2024 --races monza,silverstone
    python run_results.py --season 2024 --overwrite           # replace existing rows

Equivalent module invocation on a standard interpreter:

    python -m backend.src.pipeline.results_ingest --season 2024

Races that already have results are skipped unless ``--overwrite`` is passed, so
the curated seed data is safe by default.
"""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
_backend = _root / "backend"
for _p in [str(_root), str(_backend)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.src.pipeline.results_ingest import main  # noqa: E402  (after sys.path setup)


if __name__ == "__main__":
    raise SystemExit(main())
