import io
import xml.etree.ElementTree as ET
import zipfile

from geopulse.export.datapackage import build_manifest, events_to_datapackage
from geopulse.model import Event


def make(cat="earthquakes", **kw):
    base = dict(category=cat, lat=34.0, lon=-118.0, time="2026-07-03T12:00:00Z",
                title="quake", severity="severe", source="USGS", license="PD")
    base.update(kw)
    return Event(**base)


def _open(data):
    return zipfile.ZipFile(io.BytesIO(data))


def test_is_valid_zip():
    z = _open(events_to_datapackage([make()], package_uid="u"))
    assert z.testzip() is None


def test_manifest_at_root():
    z = _open(events_to_datapackage([make()], package_uid="u"))
    assert "MANIFEST.xml" in z.namelist()


def test_manifest_structure():
    z = _open(events_to_datapackage([make()], package_uid="pkg-1"))
    root = ET.fromstring(z.read("MANIFEST.xml"))
    assert root.tag == "MissionPackageManifest"
    assert root.get("version") == "2"
    config = root.find("Configuration")
    params = {p.get("name"): p.get("value") for p in config.findall("Parameter")}
    assert params["uid"] == "pkg-1"
    assert "name" in params
    assert params["onReceiveDelete"] == "false"


def test_manifest_lists_every_content_file():
    events = [make(), make(lat=1.0), make(lat=2.0)]
    z = _open(events_to_datapackage(events, package_uid="u"))
    root = ET.fromstring(z.read("MANIFEST.xml"))
    contents = root.find("Contents")
    entries = [c.get("zipEntry") for c in contents.findall("Content")]
    names = set(z.namelist())
    for e in entries:
        assert e in names, f"manifest lists {e} but it's not in the zip"


def test_each_event_has_cot_file():
    events = [make(), make(lat=1.0)]
    z = _open(events_to_datapackage(events, package_uid="u"))
    for e in events:
        entry = f"{e.id}/{e.id}.cot"
        assert entry in z.namelist()
        ET.fromstring(z.read(entry).decode().split("?>", 1)[1])


def test_kml_overlay_included():
    z = _open(events_to_datapackage([make()], package_uid="u", include_kml=True))
    assert "overlays/geopulse.kml" in z.namelist()
    ET.fromstring(z.read("overlays/geopulse.kml"))


def test_kml_overlay_can_be_excluded():
    z = _open(events_to_datapackage([make()], package_uid="u", include_kml=False))
    assert "overlays/geopulse.kml" not in z.namelist()


def test_deterministic_with_fixed_uid():
    a = events_to_datapackage([make()], package_uid="fixed")
    b = events_to_datapackage([make()], package_uid="fixed")
    # Same manifest content for same uid + events.
    za, zb = _open(a), _open(b)
    assert za.read("MANIFEST.xml") == zb.read("MANIFEST.xml")


def test_auto_uid_when_missing():
    z = _open(events_to_datapackage([make()]))
    root = ET.fromstring(z.read("MANIFEST.xml"))
    uid = {p.get("name"): p.get("value") for p in root.find("Configuration")}["uid"]
    assert uid.startswith("geopulse-")


def test_all_samples_package(all_events):
    z = _open(events_to_datapackage(all_events, package_uid="all"))
    root = ET.fromstring(z.read("MANIFEST.xml"))
    contents = root.find("Contents").findall("Content")
    # one per event + one kml overlay
    assert len(contents) == len(all_events) + 1


def test_build_manifest_directly():
    m = build_manifest("p", "name", [{"zip_entry": "a/b.cot", "uid": "x", "name": "b"}])
    root = ET.fromstring(m)
    assert root.find("Contents/Content").get("zipEntry") == "a/b.cot"
