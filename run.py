"""
Project root launcher for ApexDataHub backend.

Usage (from project root):
    python run.py                        # production-style
    python run.py --reload               # hot-reload for development
    python run.py --host 0.0.0.0 --port 8000
"""
import sys
import argparse
from pathlib import Path

# Ensure project root and backend/ are importable before uvicorn spawns workers.
_root = Path(__file__).resolve().parent
_backend = _root / "backend"
for _p in [str(_root), str(_backend)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import uvicorn  # noqa: E402 — must come after sys.path setup


def main() -> None:
    parser = argparse.ArgumentParser(description="ApexDataHub backend launcher")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable hot-reload (development)")
    args = parser.parse_args()

    uvicorn.run(
        "backend.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        reload_dirs=[str(_backend)] if args.reload else None,
    )


if __name__ == "__main__":
    main()
