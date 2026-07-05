"""Aircraft positions (ADS-B) via the OpenSky Network public API.

Source: https://opensky-network.org/api/states/all
License: OpenSky data are free for non-commercial / research use with attribution.
Purely a situational-awareness air picture (positions/altitude) - no tracking of
specific individuals, no targeting.
"""
from __future__ import annotations

import json
from typing import List

from ..model import Event
from .base import Source, register

# OpenSky /states/all vector indices.
_ICAO, _CALL, _ORIG, _TPOS, _TC, _LON, _LAT, _BALT, _ONG, _VEL, _HDG, _VR, _SENS, _GALT = range(14)


@register
class OpenSkyAviation(Source):
    category = "aviation"
    name = "OpenSky Network (ADS-B air picture)"
    url = "https://opensky-network.org/"
    fetch_url = "https://opensky-network.org/api/states/all"
    license = "Free for non-commercial/research use with attribution (OpenSky Network)"
    license_note = "Anonymous access is rate-limited; positional air picture only."
    sample_file = "aviation_opensky.json"

    def parse(self, text: str) -> List[Event]:
        data = json.loads(text)
        ts = data.get("time")
        events: List[Event] = []
        for st in data.get("states", []) or []:
            try:
                lon = st[_LON]
                lat = st[_LAT]
            except (IndexError, TypeError):
                continue
            if lat is None or lon is None:
                continue
            callsign = (st[_CALL] or "").strip() if len(st) > _CALL else ""
            alt = st[_GALT] if len(st) > _GALT else None
            events.append(
                Event(
                    category=self.category,
                    lat=float(lat),
                    lon=float(lon),
                    time=st[_TPOS] if len(st) > _TPOS and st[_TPOS] else ts,
                    title=callsign or (st[_ICAO] or "aircraft"),
                    description=(
                        f"ICAO24 {st[_ICAO]}, origin {st[_ORIG]}, "
                        f"alt {alt} m, velocity {st[_VEL] if len(st) > _VEL else None} m/s."
                    ),
                    severity="info",
                    source=self.name,
                    source_url=self.url,
                    license=self.license,
                    attrs={
                        "icao24": st[_ICAO],
                        "callsign": callsign,
                        "origin_country": st[_ORIG],
                        "geo_altitude_m": alt,
                        "heading_deg": st[_HDG] if len(st) > _HDG else None,
                        "on_ground": st[_ONG] if len(st) > _ONG else None,
                    },
                )
            )
        return events
