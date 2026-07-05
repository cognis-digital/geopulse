"""USGS earthquake feeds (GeoJSON).

Source: https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php
License: USGS data are public domain (U.S. Government work).
"""
from __future__ import annotations

import json
from typing import List

from ..model import Event
from .base import Source, register


@register
class USGSEarthquakes(Source):
    category = "earthquakes"
    name = "USGS Earthquake Hazards Program"
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php"
    fetch_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
    license = "Public Domain (USGS / U.S. Government work)"
    license_note = "USGS data are not subject to copyright; attribution requested."
    sample_file = "earthquakes_usgs.geojson"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        events: List[Event] = []
        for feat in data.get("features", []):
            props = feat.get("properties", {}) or {}
            geom = feat.get("geometry", {}) or {}
            coords = geom.get("coordinates") or [None, None, None]
            if coords[0] is None or coords[1] is None:
                continue
            mag = props.get("mag")
            try:
                magf = float(mag) if mag is not None else 0.0
            except (TypeError, ValueError):
                magf = 0.0
            events.append(
                Event(
                    category=self.category,
                    lon=float(coords[0]),
                    lat=float(coords[1]),
                    time=props.get("time"),
                    title=props.get("place") or f"M{magf} earthquake",
                    description=f"Magnitude {magf} at depth {coords[2]} km. {props.get('title', '')}",
                    severity=_mag_severity(magf),
                    source=self.name,
                    source_url=props.get("url") or self.url,
                    license=self.license,
                    attrs={
                        "magnitude": magf,
                        "depth_km": coords[2],
                        "usgs_id": feat.get("id"),
                        "felt": props.get("felt"),
                        "tsunami": props.get("tsunami"),
                    },
                )
            )
        return events


def _mag_severity(mag: float) -> str:
    if mag >= 7.0:
        return "extreme"
    if mag >= 6.0:
        return "severe"
    if mag >= 4.5:
        return "moderate"
    if mag >= 2.5:
        return "minor"
    return "info"
