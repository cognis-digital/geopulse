"""GDACS Global Disaster Alert and Coordination System (GeoRSS).

Source: https://www.gdacs.org/xml/rss.xml
License: GDACS content is freely usable with attribution (JRC / UN OCHA).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import List, Optional

from ..model import Event
from .base import Source, register

_NS = {
    "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
    "gdacs": "http://www.gdacs.org",
    "georss": "http://www.georss.org/georss",
}

_ALERT_SEV = {"red": "extreme", "orange": "severe", "green": "moderate"}


@register
class GDACSDisasters(Source):
    category = "disasters"
    name = "GDACS (Global Disaster Alert and Coordination System)"
    url = "https://www.gdacs.org/"
    fetch_url = "https://www.gdacs.org/xml/rss.xml"
    license = "Free use with attribution (JRC European Commission / UN OCHA)"
    license_note = "GeoRSS feed of active hazards (cyclones, floods, droughts, etc.)."
    sample_file = "disasters_gdacs.xml"

    def parse(self, text: str) -> List[Event]:
        root = ET.fromstring(text)
        events: List[Event] = []
        for item in root.iter("item"):
            latlon = _item_latlon(item)
            if latlon is None:
                continue
            lat, lon = latlon
            title = _text(item, "title")
            alert = (_text(item, "gdacs:alertlevel", _NS) or "").lower()
            events.append(
                Event(
                    category=self.category,
                    lat=lat,
                    lon=lon,
                    time=_text(item, "pubDate"),
                    title=title,
                    description=(_text(item, "description") or "")[:1000],
                    severity=_ALERT_SEV.get(alert, "moderate"),
                    source=self.name,
                    source_url=_text(item, "link") or self.url,
                    license=self.license,
                    attrs={
                        "alert_level": alert,
                        "event_type": _text(item, "gdacs:eventtype", _NS),
                        "country": _text(item, "gdacs:country", _NS),
                    },
                )
            )
        return events


def _text(elem, tag, ns=None) -> str:
    child = elem.find(tag, ns) if ns else elem.find(tag)
    return (child.text or "").strip() if child is not None and child.text else ""


def _item_latlon(item) -> Optional[tuple]:
    # 1) geo:lat / geo:long
    lat_e = item.find("geo:lat", _NS) or item.find("geo:Point/geo:lat", _NS)
    lon_e = item.find("geo:long", _NS) or item.find("geo:Point/geo:long", _NS)
    if lat_e is not None and lon_e is not None:
        try:
            return (float(lat_e.text), float(lon_e.text))
        except (TypeError, ValueError):
            pass
    # 2) georss:point  "lat lon"
    pt = item.find("georss:point", _NS)
    if pt is not None and pt.text:
        parts = pt.text.split()
        if len(parts) == 2:
            try:
                return (float(parts[0]), float(parts[1]))
            except ValueError:
                pass
    return None
