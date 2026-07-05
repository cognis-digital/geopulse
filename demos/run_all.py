#!/usr/bin/env python3
"""Run every geopulse demo offline (bundled samples) and assert each exits 0.

Each demo takes ONE category through ONE export format, writing artifacts into
``demos/out/``. This is the full categories x formats matrix plus a couple of
end-to-end "one command -> ATAK package / Google Earth KMZ" demos.

Usage:
    python demos/run_all.py            # offline, uses bundled samples
    GEOPULSE_OFFLINE=0 python ...      # allow live fetch (falls back to sample)
"""
from __future__ import annotations

import io
import os
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

os.environ.setdefault("GEOPULSE_OFFLINE", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from geopulse.sources import all_categories, get_source  # noqa: E402
from geopulse.export import (  # noqa: E402
    events_to_cot_documents,
    events_to_datapackage,
    events_to_geojson_str,
    events_to_kml,
    events_to_kmz,
)

OUT = ROOT / "demos" / "out"
OUT.mkdir(parents=True, exist_ok=True)

FORMATS = ("geojson", "kml", "kmz", "cot", "datapackage")


def _validate(fmt: str, blob) -> None:
    """Prove the artifact is actually valid for its target tool."""
    if fmt == "geojson":
        import json
        json.loads(blob)
    elif fmt == "kml":
        ET.fromstring(blob)
    elif fmt == "kmz":
        z = zipfile.ZipFile(io.BytesIO(blob))
        ET.fromstring(z.read("doc.kml"))
    elif fmt == "cot":
        for doc in blob:
            ET.fromstring(doc.split("?>", 1)[1])
    elif fmt == "datapackage":
        z = zipfile.ZipFile(io.BytesIO(blob))
        assert "MANIFEST.xml" in z.namelist()
        ET.fromstring(z.read("MANIFEST.xml"))


def demo(category: str, fmt: str) -> int:
    src = get_source(category)
    events = src.fetch(allow_network=False)
    if fmt == "geojson":
        blob = events_to_geojson_str(events)
        (OUT / f"{category}.geojson").write_text(blob, encoding="utf-8")
    elif fmt == "kml":
        blob = events_to_kml(events, name=f"geopulse {category}")
        (OUT / f"{category}.kml").write_text(blob, encoding="utf-8")
    elif fmt == "kmz":
        blob = events_to_kmz(events, name=f"geopulse {category}")
        (OUT / f"{category}.kmz").write_bytes(blob)
    elif fmt == "cot":
        blob = events_to_cot_documents(events)
        d = OUT / f"{category}_cot"
        d.mkdir(exist_ok=True)
        for e, doc in zip(events, blob):
            (d / f"{e.id}.cot").write_text(doc, encoding="utf-8")
    elif fmt == "datapackage":
        blob = events_to_datapackage(events, package_name=f"geopulse {category}",
                                     package_uid=f"geopulse-{category}")
        (OUT / f"{category}.zip").write_bytes(blob)
    _validate(fmt, blob)
    print(f"  OK  {category:14s} -> {fmt:12s} ({len(events)} events)")
    return 0


def main() -> int:
    cats = all_categories()
    print(f"geopulse demos: {len(cats)} categories x {len(FORMATS)} formats "
          f"(offline={os.environ.get('GEOPULSE_OFFLINE')})")
    failures = 0
    total = 0
    for cat in cats:
        for fmt in FORMATS:
            total += 1
            try:
                demo(cat, fmt)
            except Exception as exc:  # pragma: no cover
                failures += 1
                print(f"  FAIL {cat} -> {fmt}: {exc}")

    # End-to-end headline demos: everything -> ATAK package + Google Earth KMZ.
    print("\nEnd-to-end:")
    from geopulse.sources import all_sources
    allev = []
    for s in all_sources():
        allev += s.fetch(allow_network=False)
    dp = events_to_datapackage(allev, package_name="geopulse ALL", package_uid="geopulse-all")
    (OUT / "geopulse_ALL_atak.zip").write_bytes(dp)
    _validate("datapackage", dp)
    print(f"  OK  ALL categories -> ATAK Data Package ({len(allev)} events)")
    kmz = events_to_kmz(allev, name="geopulse ALL")
    (OUT / "geopulse_ALL_googleearth.kmz").write_bytes(kmz)
    _validate("kmz", kmz)
    print(f"  OK  ALL categories -> Google Earth KMZ ({len(allev)} events)")
    total += 2

    print(f"\n{total - failures}/{total} demos passed, artifacts in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
