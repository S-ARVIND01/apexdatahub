"""
Root pytest configuration for ApexDataHub.

Ensures the project root is importable so tests can use ``backend.*`` imports
regardless of the interpreter's import-path behaviour.  Some Windows / embedded
Python builds (a ``python3xx._pth`` layout) do not add the current working
directory to ``sys.path``, which otherwise makes the documented command

    python -m pytest backend/tests -v

fail with ``ModuleNotFoundError: No module named 'backend'``.
"""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
