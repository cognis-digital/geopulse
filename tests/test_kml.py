import io
import xml.etree.ElementTree as ET
import zipfile

from geopulse.export.kml import (
    CATEGORY_STYLE,
    events_to_kml,
    events_to_kmz,
)
from geopulse.model import Event

KML_NS = "{http://www.opengis.net/kml/2.2}"


def make(cat="earthquakes", **kw):
    base = dict(category=cat, lat=34.0, lon=-118.0, time="2026-07-03T12:00:00Z",
                title="quake", severity="severe", source="USGS", license="PD")
    base.update(kw)
    return Event(**base)


def test_kml_is_wellformed():
    root = ET.fromstring(events_to_kml([make()]))
    assert root.tag == KML_NS + "kml"


def test_kml_has_document():
    root = ET.fromstring(events_to_kml([make()]))
    assert root.find(KML_NS + "Document") is not None


def test_folder_per_category():
    events = [make("earthquakes"), make("weather", lat=40.0), make("wildfires", lat=35.0)]
    root = ET.fromstring(events_to_kml(events))
    doc = root.find(KML_NS + "Document")
    folders = doc.findall(KML_NS + "Folder")
    names = {f.find(KML_NS + "name").text for f in folders}
    assert names == {"earthquakes", "weather", "wildfires"}


def test_placemark_has_point_coordinates():
    root = ET.fromstring(events_to_kml([make()]))
    coords = root.iter(KML_NS + "coordinates")
    c = next(coords).text
    lon, lat, alt = c.split(",")
    assert abs(float(lon) - (-118.0)) < 1e-6
    assert abs(float(lat) - 34.0) < 1e-6


def test_placemark_has_timestamp():
    root = ET.fromstring(events_to_kml([make("earthquakes")]))
    assert any(True for _ in root.iter(KML_NS + "TimeStamp"))


def test_aviation_uses_timespan():
    root = ET.fromstring(events_to_kml([make("aviation", severity="info")]))
    assert any(True for _ in root.iter(KML_NS + "TimeSpan"))


def test_styles_defined_and_referenced():
    root = ET.fromstring(events_to_kml([make()]))
    doc = root.find(KML_NS + "Document")
    styles = doc.findall(KML_NS + "Style")
    style_ids = {s.get("id") for s in styles}
    assert style_ids
    # every styleUrl must reference a defined style
    for su in root.iter(KML_NS + "styleUrl"):
        assert su.text.lstrip("#") in style_ids


def test_style_has_icon_href():
    root = ET.fromstring(events_to_kml([make()]))
    hrefs = [h.text for h in root.iter(KML_NS + "href")]
    assert any(h.endswith(".png") for h in hrefs)


def test_every_category_has_a_style_mapping():
    for cat in ("earthquakes", "wildfires", "weather", "volcanoes", "disasters",
                "aviation", "spaceweather", "tsunami", "geopolitical"):
        assert cat in CATEGORY_STYLE


def test_kmz_is_valid_zip_with_doc_kml():
    data = events_to_kmz([make()])
    z = zipfile.ZipFile(io.BytesIO(data))
    assert "doc.kml" in z.namelist()
    # doc.kml inside is itself valid KML
    ET.fromstring(z.read("doc.kml"))


def test_kml_all_samples(all_events):
    root = ET.fromstring(events_to_kml(all_events))
    placemarks = list(root.iter(KML_NS + "Placemark"))
    assert len(placemarks) == len(all_events)


def test_kmz_all_samples_opens(all_events):
    z = zipfile.ZipFile(io.BytesIO(events_to_kmz(all_events)))
    ET.fromstring(z.read("doc.kml"))
