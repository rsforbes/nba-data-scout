"""Pytest configuration for tests."""

import sys
from pathlib import Path

# Add tests directory to Python path to allow importing from tests.fakes
tests_dir = Path(__file__).parent
if str(tests_dir) not in sys.path:
    sys.path.insert(0, str(tests_dir))
