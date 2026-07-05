import pytest

from geopulse.model import CATEGORIES
from geopulse.sources import all_categories, all_sources, get_source


EXPECTED = {
    "earthquakes", "wildfires", "weather", "volcanoes", "disasters",
    "aviation", "spaceweather", "tsunami", "geopolitical",
}


def test_all_expected_categories_registered():
    assert set(all_categories()) == EXPECTED


def test_all_categories_are_canonical():
    for c in all_categories():
        assert c in CATEGORIES


def test_get_unknown_raises():
    with pytest.raises(KeyError):
        get_source("nonsense")


@pytest.mark.parametrize("cat", sorted(EXPECTED))
def test_source_has_metadata(cat):
    s = get_source(cat)
    m = s.meta()
    assert m["name"]
    assert m["license"], f"{cat} missing license"
    assert m["fetch_url"].startswith("http")
    assert s.sample_path().exists(), f"{cat} sample missing"


@pytest.mark.parametrize("cat", sorted(EXPECTED))
def test_sample_parses_to_events(cat):
    s = get_source(cat)
    events = s.parse_sample()
    assert len(events) >= 1, f"{cat} produced no events"
    for e in events:
        assert e.category == cat
        assert -90 <= e.lat <= 90, f"{cat} bad lat {e.lat}"
        assert -180 <= e.lon <= 180, f"{cat} bad lon {e.lon}"
        assert e.time.tzinfo is not None
        assert e.source
        assert e.license
        assert e.id


def test_offline_fetch_falls_back_to_sample(sources):
    # conftest set GEOPULSE_OFFLINE=1; fetch must still return events.
    for s in sources:
        events = s.fetch(allow_network=True)
        assert len(events) >= 1


def test_ids_unique_within_category():
    for s in all_sources():
        ids = [e.id for e in s.parse_sample()]
        assert len(ids) == len(set(ids)), f"{s.category} has duplicate ids"


def test_earthquake_magnitude_severity():
    from geopulse.sources.earthquakes import _mag_severity
    assert _mag_severity(7.5) == "extreme"
    assert _mag_severity(6.2) == "severe"
    assert _mag_severity(5.0) == "moderate"
    assert _mag_severity(3.0) == "minor"
    assert _mag_severity(1.0) == "info"


def test_weather_centroid_from_polygon():
    from geopulse.sources.weather import _centroid
    geom = {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]]}
    lat, lon = _centroid(geom)
    assert 0 <= lat <= 2 and 0 <= lon <= 2


def test_weather_centroid_none_for_empty():
    from geopulse.sources.weather import _centroid
    assert _centroid(None) is None
    assert _centroid({"type": "Point", "coordinates": []}) is None


def test_aviation_positions_only():
    events = get_source("aviation").parse_sample()
    # air picture events are informational, never severe/targeting
    assert all(e.severity == "info" for e in events)


def test_spaceweather_severity_scale():
    from geopulse.sources.spaceweather import _space_severity
    assert _space_severity("ALERT: Geomagnetic G4 Conditions") == "severe"
    assert _space_severity("WATCH: G1 Minor") == "minor"
    assert _space_severity("Summary text") == "info"
