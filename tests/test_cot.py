import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import pytest

from geopulse.export.cot import (
    CATEGORY_COT_TYPE,
    cot_type_for,
    event_to_cot,
    event_to_cot_element,
    events_to_cot_bundle,
    events_to_cot_documents,
)
from geopulse.model import Event, parse_time


def make(cat="earthquakes", **kw):
    base = dict(category=cat, lat=34.0, lon=-118.0, time="2026-07-03T12:00:00Z",
                title="M5.5 - near test", severity="severe", source="USGS",
                source_url="https://example.gov", license="Public Domain",
                description="a description")
    base.update(kw)
    return Event(**base)


def test_cot_is_wellformed_xml():
    doc = event_to_cot(make())
    root = ET.fromstring(doc.split("?>", 1)[1])
    assert root.tag == "event"


def test_cot_required_attributes():
    ev = event_to_cot_element(make())
    for attr in ("version", "type", "time", "start", "stale", "uid"):
        assert ev.get(attr), f"missing {attr}"
    assert ev.get("version") == "2.0"


def test_cot_uid_matches_event_id():
    e = make()
    ev = event_to_cot_element(e)
    assert ev.get("uid") == e.id


def test_cot_has_point_with_lat_lon():
    ev = event_to_cot_element(make())
    pt = ev.find("point")
    assert pt is not None
    assert abs(float(pt.get("lat")) - 34.0) < 1e-6
    assert abs(float(pt.get("lon")) - (-118.0)) < 1e-6


def test_cot_detail_has_contact_remarks_color():
    ev = event_to_cot_element(make())
    detail = ev.find("detail")
    assert detail.find("contact").get("callsign")
    assert detail.find("remarks").text
    assert detail.find("color").get("argb")


def test_stale_after_start():
    ev = event_to_cot_element(make())
    start = parse_time(ev.get("start"))
    stale = parse_time(ev.get("stale"))
    assert stale > start


def test_type_codes_are_benign_no_hostile():
    # No CoT type may be a hostile atom (a-h-*) - that would be targeting.
    for cat, t in CATEGORY_COT_TYPE.items():
        assert not t.startswith("a-h-"), f"{cat} uses hostile affiliation {t}"
        # friendly atoms and neutral bits markers only
        assert t.startswith("a-f-") or t.startswith("b-"), f"{cat} type {t}"


def test_default_type_benign():
    assert cot_type_for("unknown-cat").startswith("b-")


def test_provenance_in_detail():
    ev = event_to_cot_element(make())
    prov = ev.find("detail/__geopulse")
    assert prov.get("source") == "USGS"
    assert prov.get("license") == "Public Domain"
    assert prov.get("category") == "earthquakes"


def test_bundle_contains_all_events():
    events = [make(), make(lat=1.0), make(lat=2.0)]
    bundle = events_to_cot_bundle(events)
    root = ET.fromstring(bundle.split("?>", 1)[1])
    assert len(root.findall("event")) == 3


def test_documents_one_per_event_all_parse():
    events = [make(), make(lat=1.0)]
    docs = events_to_cot_documents(events)
    assert len(docs) == 2
    for d in docs:
        ET.fromstring(d.split("?>", 1)[1])


def test_all_sample_events_produce_valid_cot(all_events):
    assert len(all_events) > 40
    for e in all_events:
        doc = event_to_cot(e)
        root = ET.fromstring(doc.split("?>", 1)[1])
        assert root.tag == "event"
        assert root.find("point") is not None


def test_aviation_uses_friendly_air_atom():
    assert CATEGORY_COT_TYPE["aviation"].startswith("a-f-A")
