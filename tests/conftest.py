import os
import sys
from pathlib import Path

import pytest

# Ensure offline for the whole test run: never touch the network in CI.
os.environ["GEOPULSE_OFFLINE"] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from geopulse.sources import all_sources, get_source  # noqa: E402


@pytest.fixture(scope="session")
def all_events():
    events = []
    for s in all_sources():
        events.extend(s.parse_sample())
    return events


@pytest.fixture(scope="session")
def sources():
    return all_sources()
