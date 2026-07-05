#!/usr/bin/env python3
"""Headline demo: pull ALL live feeds and produce a Google Earth KMZ.

Offline by default (bundled samples). Set GEOPULSE_OFFLINE=0 for live fetch.

Import into Google Earth: File -> Open -> select the .kmz  (or double-click on
desktop). Each category becomes a folder with styled, time-stamped placemarks.
"""
import io
import os
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

os.environ.setdefault("GEOPULSE_OFFLINE", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from geopulse.sources import all_sources
from geopulse.export import events_to_kmz

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)


def main() -> int:
    events = []
    for s in all_sources():
        events += s.fetch(allow_network=True)
    path = OUT / "geopulse_google_earth.kmz"
    data = events_to_kmz(events, name="geopulse situational awareness")
    path.write_bytes(data)

    z = zipfile.ZipFile(io.BytesIO(data))
    ET.fromstring(z.read("doc.kml"))
    print(f"Google Earth KMZ: {len(events)} events -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
