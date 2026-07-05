"""Cursor-on-Target (CoT) 2.0 exporter.

Produces well-formed CoT ``<event>`` XML that imports into ATAK.

SCOPE: benign situational-awareness type codes ONLY. We use neutral / friendly
atom and marker types (a-f-G-U, a-f-G, b-m-p-s-m, b-a-o alerts). We NEVER emit
hostile-affiliation atoms for engagement/targeting. Category -> type mapping is
awareness/sensor/alert oriented.

CoT reference: the event schema per MITRE "Cursor-on-Target Message Router
User's Guide" and the ATAK/TAK CoT 2.0 conventions.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import timedelta
from typing import Dict, List

from ..model import Event, to_iso

# --- Benign situational-awareness CoT type mapping ---------------------------
# a-f-*  = atom, friendly (SA marker, NOT a hostile track)
# b-*    = bits / battle-dimension-neutral markers & alerts
# We keep everything friendly/neutral/awareness. No hostile (a-h-*) types.
CATEGORY_COT_TYPE: Dict[str, str] = {
    "earthquakes": "b-m-p-s-m",       # sensor point of interest marker
    "wildfires": "b-r-f-h-c",         # CBRN/hazard - fire hotspot advisory marker
    "weather": "b-w-p",               # weather point advisory
    "volcanoes": "b-m-p-s-m",         # sensor/hazard marker
    "disasters": "b-m-p-s-m",         # generic hazard/incident marker
    "aviation": "a-f-A-C",            # atom, friendly, Air, Civil (awareness air picture)
    "spaceweather": "b-m-p-i",        # informational point marker
    "tsunami": "b-m-p-s-m",           # hazard marker
    "geopolitical": "b-m-p-s-p",      # sensor point (OSINT awareness) marker
}
DEFAULT_TYPE = "b-m-p-s-m"

# Coarse severity -> ARGB color (TAK convention: signed 32-bit int, opaque).
SEVERITY_COLOR: Dict[str, int] = {
    "info": -16711936,      # green
    "minor": -256,          # yellow
    "moderate": -32768,     # orange-ish
    "severe": -23296,       # deep orange
    "extreme": -65536,      # red
}

# Stale windows (how long ATAK keeps the marker) by category, seconds.
CATEGORY_STALE: Dict[str, int] = {
    "aviation": 300,          # air picture is transient
    "weather": 3600,
    "earthquakes": 21600,
    "wildfires": 43200,
    "spaceweather": 21600,
    "default": 86400,
}


def cot_type_for(category: str) -> str:
    return CATEGORY_COT_TYPE.get(category, DEFAULT_TYPE)


def event_to_cot_element(event: Event) -> ET.Element:
    """Return a CoT ``<event>`` Element for a single event."""
    stale_secs = CATEGORY_STALE.get(event.category, CATEGORY_STALE["default"])
    start = event.time
    stale = start + timedelta(seconds=stale_secs)

    ev = ET.Element(
        "event",
        {
            "version": "2.0",
            "uid": event.id,
            "type": cot_type_for(event.category),
            "how": "m-g",  # machine-generated, GPS-derived
            "time": to_iso(start),
            "start": to_iso(start),
            "stale": to_iso(stale),
        },
    )
    ET.SubElement(
        ev,
        "point",
        {
            "lat": f"{event.lat:.6f}",
            "lon": f"{event.lon:.6f}",
            "hae": str(event.attrs.get("geo_altitude_m") or "9999999.0"),
            "ce": "9999999.0",
            "le": "9999999.0",
        },
    )
    detail = ET.SubElement(ev, "detail")
    ET.SubElement(detail, "contact", {"callsign": (event.title or event.id)[:64]})
    remarks = ET.SubElement(detail, "remarks")
    remarks.text = _remarks(event)
    ET.SubElement(
        detail,
        "color",
        {"argb": str(SEVERITY_COLOR.get(event.severity, SEVERITY_COLOR["info"]))},
    )
    # Provenance so importers can see the open-source attribution.
    ET.SubElement(
        detail,
        "__geopulse",
        {
            "category": event.category,
            "severity": event.severity,
            "source": event.source[:128],
            "source_url": event.source_url[:256],
            "license": event.license[:128],
        },
    )
    return ev


def _remarks(event: Event) -> str:
    parts = [event.description or event.title]
    parts.append(f"[{event.category}/{event.severity}]")
    parts.append(f"Source: {event.source}")
    if event.license:
        parts.append(f"License: {event.license}")
    return " | ".join(p for p in parts if p)


def event_to_cot(event: Event) -> str:
    """Single-event CoT XML document (declaration + <event>)."""
    ev = event_to_cot_element(event)
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + _tostr(ev)


def events_to_cot_documents(events: List[Event]) -> List[str]:
    """One CoT document per event (ATAK ingests one <event> per message)."""
    return [event_to_cot(e) for e in events]


def events_to_cot_bundle(events: List[Event]) -> str:
    """A single XML wrapper containing many <event> elements (for inspection)."""
    root = ET.Element("events")
    for e in events:
        root.append(event_to_cot_element(e))
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + _tostr(root)


def _tostr(elem: ET.Element) -> str:
    return ET.tostring(elem, encoding="unicode")
