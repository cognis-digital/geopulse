from datetime import datetime, timezone

import pytest

from geopulse.model import (
    CATEGORIES,
    Event,
    dump_events,
    load_events,
    parse_time,
    to_iso,
)


def make(**kw):
    base = dict(category="earthquakes", lat=34.0, lon=-118.0, time="2026-07-03T12:00:00Z",
               title="test", source="src")
    base.update(kw)
    return Event(**base)


def test_categories_frozen():
    assert "earthquakes" in CATEGORIES
    assert len(CATEGORIES) == 9


def test_event_coerces_types():
    e = make(lat="10", lon="20")
    assert e.lat == 10.0 and isinstance(e.lat, float)
    assert e.lon == 20.0


def test_event_time_is_aware_utc():
    e = make()
    assert e.time.tzinfo is not None
    assert e.time.utcoffset().total_seconds() == 0


def test_deterministic_id_stable():
    a = make()
    b = make()
    assert a.id == b.id
    assert a.id.startswith("geopulse-earthquakes-")


def test_id_changes_with_location():
    a = make()
    b = make(lat=1.0)
    assert a.id != b.id


def test_invalid_severity_falls_back():
    e = make(severity="apocalyptic")
    assert e.severity == "info"


def test_severity_rank_ordering():
    assert make(severity="info").severity_rank < make(severity="extreme").severity_rank


def test_roundtrip_dict():
    e = make(severity="severe", attrs={"magnitude": 5.5})
    d = e.to_dict()
    e2 = Event.from_dict(d)
    assert e2.id == e.id
    assert e2.attrs["magnitude"] == 5.5
    assert e2.severity == "severe"


def test_roundtrip_json_list():
    events = [make(), make(lat=5.0)]
    text = dump_events(events)
    back = load_events(text)
    assert [e.id for e in back] == [e.id for e in events]


def test_from_dict_ignores_unknown_keys():
    e = Event.from_dict({"category": "weather", "lat": 1, "lon": 2,
                         "time": "2026-01-01T00:00:00Z", "bogus": 123})
    assert e.category == "weather"


@pytest.mark.parametrize("value,expected_year", [
    ("2026-07-03T12:00:00Z", 2026),
    ("2026-07-03T12:00:00.500Z", 2026),
    ("2026-07-03 12:00:00", 2026),
    ("2026-07-03", 2026),
    (1783000000, 2026),
    (1783000000000, 2026),
])
def test_parse_time_formats(value, expected_year):
    dt = parse_time(value)
    assert dt.tzinfo is not None
    assert dt.year == expected_year


def test_parse_time_rss_pubdate():
    dt = parse_time("Fri, 03 Jul 2026 12:00:00 GMT")
    assert dt.year == 2026 and dt.month == 7


def test_to_iso_has_z_and_millis():
    dt = datetime(2026, 7, 3, 12, 0, 0, 123000, tzinfo=timezone.utc)
    s = to_iso(dt)
    assert s.endswith("Z")
    assert s == "2026-07-03T12:00:00.123Z"


def test_parse_time_bad_value_returns_now():
    dt = parse_time("not-a-date")
    assert dt.tzinfo is not None
