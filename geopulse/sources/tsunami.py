"""Tsunami messages (NOAA NWS Tsunami Warning System, CAP/Atom).

Source: https://www.tsunami.gov/ (NTWC/PTWC CAP feed via api.weather.gov products)
License: NOAA / NWS public domain.
This uses api.weather.gov's tsunami product alerts (GeoJSON) as the machine feed.
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..model import Event
from .base import Source, register

_SEV = {"extreme": "extreme", "severe": "severe", "moderate": "moderate", "minor": "minor"}


@register
class NOAATsunami(Source):
    category = "tsunami"
    name = "NOAA NWS Tsunami Warning System (PTWC/NTWC)"
    url = "https://www.tsunami.gov/"
    # Tsunami-type alerts from the NWS alerts API.
    fetch_url = "https://api.weather.gov/alerts/active?event=Tsunami%20Warning,Tsunami%20Advisory,Tsunami%20Watch"
    license = "Public Domain (NOAA / U.S. Government work)"
    license_note = "Filtered NWS alerts for tsunami products; falls back to sample when quiet/offline."
    sample_file = "tsunami_noaa.geojson"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        events: List[Event] = []
        for feat in data.get("features", []):
            props = feat.get("properties", {}) or {}
            latlon = _centroid(feat.get("geometry"))
            if latlon is None:
                # Tsunami messages may carry a point in parameters; default to coast reference.
                latlon = (0.0, 0.0)
            lat, lon = latlon
            events.append(
                Event(
                    category=self.category,
                    lat=lat,
                    lon=lon,
                    time=props.get("effective") or props.get("sent"),
                    title=props.get("event") or "Tsunami message",
                    description=(props.get("headline") or props.get("description") or "")[:1500],
                    severity=_SEV.get(str(props.get("severity", "")).lower(), "severe"),
                    source=self.name,
                    source_url=props.get("@id") or self.url,
                    license=self.license,
                    attrs={
                        "areas": props.get("areaDesc"),
                        "urgency": props.get("urgency"),
                        "expires": props.get("expires"),
                    },
                )
            )
        return events


def _centroid(geom: Optional[dict]) -> Optional[Tuple[float, float]]:
    if not geom or not geom.get("coordinates"):
        return None
    pts = list(_iter_points(geom["coordinates"]))
    if not pts:
        return None
    return (sum(p[1] for p in pts) / len(pts), sum(p[0] for p in pts) / len(pts))


def _iter_points(coords):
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
