import json

from geopulse.export.geojson import events_to_geojson, events_to_geojson_str
from geopulse.model import Event


def make(**kw):
    base = dict(category="earthquakes", lat=34.0, lon=-118.0,
                time="2026-07-03T12:00:00Z", title="q", source="USGS",
                license="PD", attrs={"magnitude": 5.5})
    base.update(kw)
    return Event(**base)


def test_feature_collection_shape():
    fc = events_to_geojson([make()])
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) == 1
    f = fc["features"][0]
    assert f["type"] == "Feature"
    assert f["geometry"]["type"] == "Point"


def test_coordinates_lon_lat_order():
    f = events_to_geojson([make()])["features"][0]
    assert f["geometry"]["coordinates"] == [-118.0, 34.0]


def test_properties_include_provenance_and_attrs():
    f = events_to_geojson([make()])["features"][0]
    p = f["properties"]
    assert p["source"] == "USGS"
    assert p["license"] == "PD"
    assert p["attr_magnitude"] == 5.5
    assert p["category"] == "earthquakes"


def test_feature_id_is_event_id():
    e = make()
    f = events_to_geojson([e])["features"][0]
    assert f["id"] == e.id


def test_str_is_valid_json(all_events):
    s = events_to_geojson_str(all_events)
    data = json.loads(s)
    assert len(data["features"]) == len(all_events)
