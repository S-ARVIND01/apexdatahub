"""
Telemetry ingestion launcher for ApexDataHub (Phase 5).

Usage (from the project root):

    python run_ingest.py --season 2024 --race monza --all-drivers
    python run_ingest.py --season 2024 --race monza --drivers LEC,NOR --laps 33,34

Equivalent module invocation on a standard interpreter:

    python -m backend.src.pipeline.telemetry_ingest --season 2024 --race monza --all-drivers

This launcher bootstraps ``sys.path`` the same way ``run.py`` does, so the
command also works on interpreters that do not add the working directory to
``sys.path`` automatically.
"""
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
_backend = _root / "backend"
for _p in [str(_root), str(_backend)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

from backend.src.pipeline.telemetry_ingest import main  # noqa: E402  (after sys.path setup)


if __name__ == "__main__":
    raise SystemExit(main())
