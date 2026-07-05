"""NWS / NOAA severe-weather alerts (CAP via api.weather.gov GeoJSON).

Source: https://api.weather.gov/alerts/active
License: U.S. National Weather Service data are public domain.
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..model import Event
from .base import Source, register

_SEV_MAP = {
    "extreme": "extreme",
    "severe": "severe",
    "moderate": "moderate",
    "minor": "minor",
    "unknown": "info",
}


@register
class NWSAlerts(Source):
    category = "weather"
    name = "NOAA / National Weather Service Alerts (CAP)"
    url = "https://www.weather.gov/"
    fetch_url = "https://api.weather.gov/alerts/active"
    license = "Public Domain (NOAA / U.S. Government work)"
    license_note = "api.weather.gov requires a descriptive User-Agent; sent automatically."
    sample_file = "weather_nws.geojson"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        events: List[Event] = []
        for feat in data.get("features", []):
            props = feat.get("properties", {}) or {}
            latlon = _centroid(feat.get("geometry"))
            if latlon is None:
                # Zone-only alerts sometimes lack geometry; skip if we can't place them.
                continue
            lat, lon = latlon
            sev = _SEV_MAP.get(str(props.get("severity", "")).lower(), "info")
            events.append(
                Event(
                    category=self.category,
                    lat=lat,
                    lon=lon,
                    time=props.get("effective") or props.get("sent"),
                    title=props.get("event") or "Weather alert",
                    description=(props.get("headline") or props.get("description") or "")[:1000],
                    severity=sev,
                    source=self.name,
                    source_url=props.get("@id") or self.fetch_url,
                    license=self.license,
                    attrs={
                        "urgency": props.get("urgency"),
                        "certainty": props.get("certainty"),
                        "areas": props.get("areaDesc"),
                        "expires": props.get("expires"),
                        "cap_event": props.get("event"),
                    },
                )
            )
        return events


def _centroid(geom: Optional[dict]) -> Optional[Tuple[float, float]]:
    if not geom:
        return None
    gtype = geom.get("type")
    coords = geom.get("coordinates")
    if not coords:
        return None
    pts = list(_iter_points(coords))
    if not pts:
        return None
    lon = sum(p[0] for p in pts) / len(pts)
    lat = sum(p[1] for p in pts) / len(pts)
    return (lat, lon)


def _iter_points(coords):
    """Yield (lon, lat) pairs from arbitrarily nested GeoJSON coordinates."""
    if (
        isinstance(coords, (list, tuple))
        and len(coords) >= 2
        and all(isinstance(c, (int, float)) for c in coords[:2])
    ):
        yield (float(coords[0]), float(coords[1]))
        return
    if isinstance(coords, (list, tuple)):
        for c in coords:
            yield from _iter_points(c)
