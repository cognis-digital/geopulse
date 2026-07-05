"""Space weather (NOAA SWPC) notifications / alerts.

Source: https://services.swpc.noaa.gov/products/alerts.json
License: NOAA SWPC data are public domain.
Space-weather events are not geolocated to a point; they are placed at a
nominal marker (sub-solar / geomagnetic reference) so they appear on the map as
an advisory. Attributes carry the full text.
"""
from __future__ import annotations

import json
import re
from typing import List

from ..model import Event
from .base import Source, register


@register
class SWPCSpaceWeather(Source):
    category = "spaceweather"
    name = "NOAA Space Weather Prediction Center (SWPC)"
    url = "https://www.swpc.noaa.gov/"
    fetch_url = "https://services.swpc.noaa.gov/products/alerts.json"
    license = "Public Domain (NOAA / U.S. Government work)"
    license_note = "Non-geolocated advisories placed at a nominal geomagnetic reference marker."
    sample_file = "spaceweather_swpc.json"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        events: List[Event] = []
        for i, row in enumerate(data):
            msg = row.get("message", "") or ""
            issue = row.get("issue_datetime") or row.get("issue_time")
            code = (row.get("product_id") or "").strip()
            first_line = msg.strip().splitlines()[0] if msg.strip() else "Space weather alert"
            events.append(
                Event(
                    category=self.category,
                    # Nominal reference near the geomagnetic pole; advisory marker only.
                    lat=82.0,
                    lon=-72.0,
                    time=issue,
                    title=first_line[:120],
                    description=msg[:2000],
                    severity=_space_severity(msg),
                    source=self.name,
                    source_url=self.url,
                    license=self.license,
                    attrs={"product_id": code, "index": i},
                )
            )
        return events


def _space_severity(msg: str) -> str:
    m = msg.upper()
    if re.search(r"\bG5\b|\bR5\b|\bS5\b|EXTREME", m):
        return "extreme"
    if re.search(r"\bG4\b|\bR4\b|\bS4\b|\bG3\b|\bR3\b|\bS3\b|SEVERE|STRONG", m):
        return "severe"
    if re.search(r"\bG2\b|\bR2\b|\bS2\b|MODERATE", m):
        return "moderate"
    if re.search(r"\bG1\b|\bR1\b|\bS1\b|MINOR|WATCH|WARNING", m):
        return "minor"
    return "info"
