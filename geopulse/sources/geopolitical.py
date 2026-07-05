"""Geopolitical / security OSINT events via GDELT (public).

Source: https://www.gdeltproject.org/  (GDELT DOC 2.0 GeoJSON geo API)
License: GDELT is an open platform; free to use with attribution. This is OSINT
event *geolocation for situational awareness* only - not targeting.

We use the GEO 2.0 API which returns a GeoJSON of geolocated news mentions for a
query, defaulting to a broad situational-awareness query.
"""
from __future__ import annotations

import json
import os
import urllib.parse
from typing import List

from ..model import Event
from .base import Source, register

_DEFAULT_QUERY = os.environ.get(
    "GEOPULSE_GDELT_QUERY",
    "(disaster OR evacuation OR flood OR earthquake OR wildfire OR humanitarian)",
)


@register
class GDELTGeopolitical(Source):
    category = "geopolitical"
    name = "GDELT Project (geolocated OSINT news events)"
    url = "https://www.gdeltproject.org/"
    fetch_url = (
        "https://api.gdeltproject.org/api/v2/geo/geo?query="
        + urllib.parse.quote(_DEFAULT_QUERY)
        + "&format=GeoJSON&timespan=24H"
    )
    license = "Open data, free with attribution (The GDELT Project)"
    license_note = (
        "OSINT event geolocation for situational awareness only. "
        "Deliberately NOT ACLED (licensed) - GDELT is open."
    )
    sample_file = "geopolitical_gdelt.geojson"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        events: List[Event] = []
        for feat in data.get("features", []):
            geom = feat.get("geometry", {}) or {}
            props = feat.get("properties", {}) or {}
            coords = geom.get("coordinates") or [None, None]
            if coords[0] is None or coords[1] is None:
                continue
            name = props.get("name") or props.get("location") or "Reported event"
            count = props.get("count") or props.get("mentions") or 0
            try:
                countn = int(count)
            except (TypeError, ValueError):
                countn = 0
            events.append(
                Event(
                    category=self.category,
                    lon=float(coords[0]),
                    lat=float(coords[1]),
                    time=props.get("date"),
                    title=name[:120],
                    description=(props.get("html") or props.get("shareimage") or name)[:1500],
                    severity=_count_severity(countn),
                    source=self.name,
                    source_url=props.get("url") or self.url,
                    license=self.license,
                    attrs={"mentions": countn, "location_name": name},
                )
            )
        return events


def _count_severity(count: int) -> str:
    if count >= 50:
        return "severe"
    if count >= 15:
        return "moderate"
    if count >= 3:
        return "minor"
    return "info"
