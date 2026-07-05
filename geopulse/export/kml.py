"""KML / KMZ exporter for Google Earth.

- One ``<Folder>`` per category.
- One ``<Placemark>`` per event with ``<TimeStamp>`` (and ``<TimeSpan>`` when a
  stale/expiry is known).
- Per-category ``<Style>`` with a colored icon; severity tweaks scale.
- KMZ = a zip of ``doc.kml`` (+ any packaged icon references).
"""
from __future__ import annotations

import io
import xml.etree.ElementTree as ET
import zipfile
from datetime import timedelta
from typing import Dict, List

from ..model import Event, to_iso

KML_NS = "http://www.opengis.net/kml/2.2"

# Per-category icon (Google-hosted pushpin palette) + AABBGGRR color.
CATEGORY_STYLE: Dict[str, Dict[str, str]] = {
    "earthquakes": {"icon": "http://maps.google.com/mapfiles/kml/shapes/earthquake.png", "color": "ff0000ff"},
    "wildfires": {"icon": "http://maps.google.com/mapfiles/kml/shapes/firedept.png", "color": "ff0055ff"},
    "weather": {"icon": "http://maps.google.com/mapfiles/kml/shapes/rainy.png", "color": "ffff9900"},
    "volcanoes": {"icon": "http://maps.google.com/mapfiles/kml/shapes/volcano.png", "color": "ff0000cc"},
    "disasters": {"icon": "http://maps.google.com/mapfiles/kml/shapes/caution.png", "color": "ff0033ff"},
    "aviation": {"icon": "http://maps.google.com/mapfiles/kml/shapes/airports.png", "color": "ff00ff00"},
    "spaceweather": {"icon": "http://maps.google.com/mapfiles/kml/shapes/star.png", "color": "ffff00ff"},
    "tsunami": {"icon": "http://maps.google.com/mapfiles/kml/shapes/water.png", "color": "ffff6600"},
    "geopolitical": {"icon": "http://maps.google.com/mapfiles/kml/shapes/info-i.png", "color": "ff00ffff"},
}
DEFAULT_STYLE = {"icon": "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png", "color": "ffffffff"}

_SEVERITY_SCALE = {"info": "0.8", "minor": "1.0", "moderate": "1.2", "severe": "1.4", "extreme": "1.7"}

_STALE_SECS = {"aviation": 600, "weather": 3600, "default": 86400}


def _style(cat: str) -> Dict[str, str]:
    return CATEGORY_STYLE.get(cat, DEFAULT_STYLE)


def events_to_kml(events: List[Event], name: str = "geopulse situational awareness") -> str:
    ET.register_namespace("", KML_NS)
    kml = ET.Element(f"{{{KML_NS}}}kml")
    doc = ET.SubElement(kml, "Document")
    _sub(doc, "name", name)
    _sub(doc, "description", "Open situational-awareness events exported by geopulse.")

    cats = sorted({e.category for e in events})
    # Define one shared style per category+severity actually used.
    used_styles = set()
    for e in events:
        used_styles.add((e.category, e.severity))
    for cat, sev in sorted(used_styles):
        st = _style(cat)
        style = ET.SubElement(doc, "Style", {"id": _style_id(cat, sev)})
        icon_style = ET.SubElement(style, "IconStyle")
        _sub(icon_style, "color", st["color"])
        _sub(icon_style, "scale", _SEVERITY_SCALE.get(sev, "1.0"))
        icon = ET.SubElement(icon_style, "Icon")
        _sub(icon, "href", st["icon"])
        label = ET.SubElement(style, "LabelStyle")
        _sub(label, "scale", "0.8")

    by_cat: Dict[str, List[Event]] = {c: [] for c in cats}
    for e in events:
        by_cat[e.category].append(e)

    for cat in cats:
        folder = ET.SubElement(doc, "Folder")
        _sub(folder, "name", cat)
        _sub(folder, "open", "0")
        for e in by_cat[cat]:
            _placemark(folder, e)

    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(kml, encoding="unicode")


def _placemark(parent: ET.Element, e: Event) -> None:
    pm = ET.SubElement(parent, "Placemark")
    _sub(pm, "name", (e.title or e.id)[:120])
    _sub(pm, "description", _description(e))
    _sub(pm, "styleUrl", "#" + _style_id(e.category, e.severity))
    stale = _STALE_SECS.get(e.category, _STALE_SECS["default"])
    if e.category in ("aviation", "weather"):
        ts = ET.SubElement(pm, "TimeSpan")
        _sub(ts, "begin", to_iso(e.time))
        _sub(ts, "end", to_iso(e.time + timedelta(seconds=stale)))
    else:
        ts = ET.SubElement(pm, "TimeStamp")
        _sub(ts, "when", to_iso(e.time))
    point = ET.SubElement(pm, "Point")
    _sub(point, "coordinates", f"{e.lon:.6f},{e.lat:.6f},0")


def _description(e: Event) -> str:
    lines = [
        e.description or e.title,
        f"Category: {e.category}",
        f"Severity: {e.severity}",
        f"Time (UTC): {to_iso(e.time)}",
        f"Source: {e.source}",
        f"License: {e.license}",
    ]
    if e.source_url:
        lines.append(f"URL: {e.source_url}")
    return "\n".join(l for l in lines if l)


def _style_id(cat: str, sev: str) -> str:
    return f"gp-{cat}-{sev}"


def _sub(parent: ET.Element, tag: str, text: str) -> ET.Element:
    el = ET.SubElement(parent, tag)
    el.text = text
    return el


def events_to_kmz(events: List[Event], name: str = "geopulse situational awareness") -> bytes:
    """KMZ = zip containing doc.kml. Icons are referenced by URL (Google-hosted),
    so no binary icons need bundling; the KMZ opens directly in Google Earth."""
    kml = events_to_kml(events, name=name)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("doc.kml", kml)
    return buf.getvalue()
