"""GeoJSON FeatureCollection exporter (bonus interop)."""
from __future__ import annotations

import json
from typing import List

from ..model import Event, to_iso


def events_to_geojson(events: List[Event]) -> dict:
    features = []
    for e in events:
        features.append(
            {
                "type": "Feature",
                "id": e.id,
                "geometry": {"type": "Point", "coordinates": [round(e.lon, 6), round(e.lat, 6)]},
                "properties": {
                    "category": e.category,
                    "title": e.title,
                    "description": e.description,
                    "severity": e.severity,
                    "time": to_iso(e.time),
                    "source": e.source,
                    "source_url": e.source_url,
                    "license": e.license,
                    **{f"attr_{k}": v for k, v in e.attrs.items()},
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


def events_to_geojson_str(events: List[Event]) -> str:
    return json.dumps(events_to_geojson(events), indent=2, sort_keys=True)
