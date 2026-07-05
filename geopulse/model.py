"""Normalized event schema for geopulse.

Every fetcher, regardless of source, produces a list of :class:`Event`.
Every exporter consumes :class:`Event` objects. This is the single pivot
that makes heterogeneous public feeds portable into ATAK / Google Earth.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(dt: datetime) -> str:
    """RFC3339 / ISO8601 in UTC with trailing Z (CoT + KML friendly)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def parse_time(value: Any) -> datetime:
    """Best-effort parse of common feed time formats into aware UTC datetime."""
    if value is None:
        return utcnow()
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, (int, float)):
        # Heuristic: USGS/GDELT use ms epochs; anything > 1e12 is ms.
        v = float(value)
        if v > 1e12:
            v /= 1000.0
        return datetime.fromtimestamp(v, tz=timezone.utc)
    s = str(value).strip()
    if not s:
        return utcnow()
    # Common ISO variants.
    fmts = [
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%Y%m%dT%H%M%SZ",
        "%Y%m%d%H%M%S",
        "%a, %d %b %Y %H:%M:%S %z",  # RSS pubDate
        "%a, %d %b %Y %H:%M:%S %Z",
    ]
    for f in fmts:
        try:
            dt = datetime.strptime(s, f)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    # Trailing-Z ISO with fromisoformat (py3.11+ handles Z, older doesn't).
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return utcnow()


# Canonical categories. Fetchers register against these.
CATEGORIES = (
    "earthquakes",
    "wildfires",
    "weather",
    "volcanoes",
    "disasters",
    "aviation",
    "spaceweather",
    "tsunami",
    "geopolitical",
)


@dataclass
class Event:
    """A single normalized situational-awareness event.

    Coordinates are WGS84 decimal degrees. ``time`` is UTC. ``severity`` is a
    coarse ordinal in {info, minor, moderate, severe, extreme} used to drive
    styling/affiliation in exporters.
    """

    category: str
    lat: float
    lon: float
    time: datetime
    title: str = ""
    description: str = ""
    severity: str = "info"
    source: str = ""
    source_url: str = ""
    license: str = ""
    attrs: Dict[str, Any] = field(default_factory=dict)
    id: str = ""

    SEVERITIES = ("info", "minor", "moderate", "severe", "extreme")

    def __post_init__(self) -> None:
        if self.category not in CATEGORIES:
            # Allow unknown categories but keep them explicit for debugging.
            pass
        self.lat = float(self.lat)
        self.lon = float(self.lon)
        if not isinstance(self.time, datetime):
            self.time = parse_time(self.time)
        if self.time.tzinfo is None:
            self.time = self.time.replace(tzinfo=timezone.utc)
        if self.severity not in self.SEVERITIES:
            self.severity = "info"
        if not self.id:
            self.id = self.compute_id()

    def compute_id(self) -> str:
        """Deterministic id derived from stable content.

        Two runs over the same feed produce identical ids so repeated exports
        de-duplicate and ATAK/GE markers update in place rather than pile up.
        """
        basis = "|".join(
            [
                self.category,
                f"{self.lat:.5f}",
                f"{self.lon:.5f}",
                to_iso(self.time),
                self.title.strip().lower(),
                self.source,
            ]
        )
        digest = hashlib.sha1(basis.encode("utf-8")).hexdigest()[:16]
        return f"geopulse-{self.category}-{digest}"

    @property
    def severity_rank(self) -> int:
        try:
            return self.SEVERITIES.index(self.severity)
        except ValueError:
            return 0

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["time"] = to_iso(self.time)
        return d

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Event":
        d = dict(d)
        d["time"] = parse_time(d.get("time"))
        # Drop unknown keys defensively.
        allowed = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in d.items() if k in allowed})


def dump_events(events: List[Event]) -> str:
    return json.dumps([e.to_dict() for e in events], indent=2, sort_keys=True)


def load_events(text: str) -> List[Event]:
    return [Event.from_dict(d) for d in json.loads(text)]
