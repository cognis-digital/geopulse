"""Volcanic activity (USGS Volcano Hazards Program CAP/GeoJSON feed).

Source: https://volcanoes.usgs.gov/hans-public/api/volcano/ (VONA / elevated status)
Also references the Smithsonian Global Volcanism Program (GVP) weekly reports.
License: USGS public domain; Smithsonian GVP data attribution requested.
"""
from __future__ import annotations

import json
from typing import List

from ..model import Event
from .base import Source, register

_COLOR_SEV = {
    "RED": "extreme",
    "ORANGE": "severe",
    "YELLOW": "moderate",
    "GREEN": "info",
    "UNASSIGNED": "info",
}


@register
class USGSVolcanoes(Source):
    category = "volcanoes"
    name = "USGS Volcano Hazards Program (with Smithsonian GVP reference)"
    url = "https://volcanoes.usgs.gov/"
    fetch_url = "https://volcanoes.usgs.gov/vsc/api/volcanoApi/elevated"
    license = "Public Domain (USGS); GVP attribution requested"
    license_note = "USGS elevated-status VONA + aviation color codes; GVP (Smithsonian) for reference."
    sample_file = "volcanoes_usgs.json"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        # API returns a list of elevated volcanoes.
        rows = data if isinstance(data, list) else data.get("volcanoes", [])
        events: List[Event] = []
        for row in rows:
            lat = row.get("lat", row.get("latitude"))
            lon = row.get("long", row.get("longitude"))
            try:
                lat = float(lat)
                lon = float(lon)
            except (TypeError, ValueError):
                continue
            color = str(row.get("colorCode") or row.get("color_code") or "UNASSIGNED").upper()
            alert = row.get("alertLevel") or row.get("alert_level") or ""
            name = row.get("vName") or row.get("volcano_name") or "Volcano"
            events.append(
                Event(
                    category=self.category,
                    lat=lat,
                    lon=lon,
                    time=row.get("sentUtc") or row.get("sent") or row.get("alertDate"),
                    title=name,
                    description=(
                        row.get("noticeSynopsis")
                        or f"Aviation color code {color}, alert level {alert}."
                    ),
                    severity=_COLOR_SEV.get(color, "info"),
                    source=self.name,
                    source_url=row.get("noticeUrl") or self.url,
                    license=self.license,
                    attrs={
                        "color_code": color,
                        "alert_level": alert,
                        "observatory": row.get("obs"),
                        "vnum": row.get("vnum"),
                        "threat": row.get("nvewsThreat"),
                    },
                )
            )
        return events
