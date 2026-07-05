#!/usr/bin/env python3
"""Headline demo: pull ALL live feeds and produce an ATAK Data Package (.zip).

Offline by default (uses bundled samples). Set GEOPULSE_OFFLINE=0 to fetch live;
it falls back to the bundled samples for any endpoint that is unreachable.

Import into ATAK: copy the resulting .zip to the device, then
  Import Manager -> Local SD -> select the file  (or drop into atak/tools/datapackage)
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
from geopulse.export import events_to_datapackage

OUT = Path(__file__).resolve().parent / "out"
OUT.mkdir(exist_ok=True)


def main() -> int:
    events = []
    for s in all_sources():
        events += s.fetch(allow_network=True)
    path = OUT / "geopulse_atak.zip"
    data = events_to_datapackage(events, package_name="geopulse SA", package_uid="geopulse-demo")
    path.write_bytes(data)

    # Prove validity.
    z = zipfile.ZipFile(io.BytesIO(data))
    assert "MANIFEST.xml" in z.namelist()
    ET.fromstring(z.read("MANIFEST.xml"))
    print(f"ATAK Data Package: {len(events)} events, {len(z.namelist())} zip entries -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
