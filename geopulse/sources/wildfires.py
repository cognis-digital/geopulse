"""NASA FIRMS active fire / thermal anomaly detections (CSV).

Source: https://firms.modaps.eosdis.nasa.gov/
The FIRMS Area API returns CSV. Live use of that API requires a free MAP_KEY;
set env GEOPULSE_FIRMS_KEY to enable live fetch. Without a key the bundled
sample (real FIRMS CSV schema) is used offline. FIRMS also publishes
key-optional near-real-time text/CSV archives.

License: NASA FIRMS data are freely available; attribution to NASA/FIRMS.
"""
from __future__ import annotations

import csv
import io
import os
from typing import List

from ..model import Event
from .base import Source, register


@register
class NASAFIRMSWildfires(Source):
    category = "wildfires"
    name = "NASA FIRMS (Fire Information for Resource Management System)"
    url = "https://firms.modaps.eosdis.nasa.gov/"
    # VIIRS S-NPP near-real-time, global, last 24h. MAP_KEY required for live.
    fetch_url = "https://firms.modaps.eosdis.nasa.gov/api/area/csv/{key}/VIIRS_SNPP_NRT/world/1"
    license = "NASA open data (free, attribution requested)"
    license_note = "Live Area API needs a free MAP_KEY (GEOPULSE_FIRMS_KEY). Key-optional archives also exist."
    sample_file = "wildfires_firms.csv"

    def endpoint(self) -> str:
        key = os.environ.get("GEOPULSE_FIRMS_KEY", "").strip()
        if key:
            return self.fetch_url.format(key=key)
        # No key -> return a URL that will fail fast so we fall back to sample.
        return self.fetch_url.format(key="MAP_KEY")

    def parse(self, text: str) -> List[Event]:
        events: List[Event] = []
        reader = csv.DictReader(io.StringIO(text))
        for row in reader:
            try:
                lat = float(row["latitude"])
                lon = float(row["longitude"])
            except (KeyError, ValueError, TypeError):
                continue
            # FIRMS: acq_date=YYYY-MM-DD, acq_time=HHMM (UTC)
            adate = row.get("acq_date", "")
            atime = str(row.get("acq_time", "0")).zfill(4)
            iso = f"{adate}T{atime[:2]}:{atime[2:]}:00Z" if adate else None
            try:
                frp = float(row.get("frp") or 0)
            except ValueError:
                frp = 0.0
            confidence = str(row.get("confidence", "")).lower()
            events.append(
                Event(
                    category=self.category,
                    lat=lat,
                    lon=lon,
                    time=iso,
                    title=f"Thermal anomaly (FRP {frp} MW)",
                    description=(
                        f"Satellite {row.get('satellite','')} detection, "
                        f"brightness {row.get('bright_ti4') or row.get('brightness','')}K, "
                        f"confidence {confidence}."
                    ),
                    severity=_fire_severity(frp, confidence),
                    source=self.name,
                    source_url=self.url,
                    license=self.license,
                    attrs={
                        "frp_mw": frp,
                        "confidence": confidence,
                        "satellite": row.get("satellite"),
                        "daynight": row.get("daynight"),
                        "brightness": row.get("bright_ti4") or row.get("brightness"),
                    },
                )
            )
        return events


def _fire_severity(frp: float, confidence: str) -> str:
    if frp >= 100:
        return "severe"
    if frp >= 30:
        return "moderate"
    if confidence in ("h", "high") or frp >= 5:
        return "minor"
    return "info"
