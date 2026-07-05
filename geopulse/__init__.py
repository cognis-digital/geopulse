"""geopulse - open situational-awareness data engine.

Pulls real public feeds (earthquakes, wildfires, weather, volcanoes, disasters,
aviation, space weather, tsunami, geopolitical OSINT) and exports them into
formats you can import into ATAK and Google Earth.

DEFENSIVE situational awareness / disaster response / force protection / OSINT
only. No targeting, no weapons, no fire-control.
"""
from __future__ import annotations

__version__ = "1.0.0"

from .model import CATEGORIES, Event  # noqa: F401
