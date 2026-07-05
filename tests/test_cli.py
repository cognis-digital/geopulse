import io
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pytest

from geopulse.cli import main


def run(argv):
    return main(argv)


def test_list_sources_json(capsys):
    rc = run(["list-sources", "--json"])
    assert rc == 0
    out = capsys.readouterr().out
    data = json.loads(out)
    assert len(data) == 9
    assert all(d["license"] for d in data)


def test_list_sources_text(capsys):
    rc = run(["list-sources"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "earthquakes" in out
    assert "license" in out


def test_fetch_to_file(tmp_path, capsys):
    out = tmp_path / "quakes.json"
    rc = run(["--offline", "fetch", "earthquakes", "--out", str(out)])
    assert rc == 0
    data = json.loads(out.read_text())
    assert len(data) >= 1
    assert all(e["category"] == "earthquakes" for e in data)


def test_pull_all(tmp_path):
    out = tmp_path / "all.json"
    rc = run(["--offline", "pull-all", "--out", str(out)])
    assert rc == 0
    data = json.loads(out.read_text())
    cats = {e["category"] for e in data}
    assert len(cats) == 9


def test_export_geojson(tmp_path):
    out = tmp_path / "x.geojson"
    rc = run(["--offline", "export", "-c", "earthquakes", "-f", "geojson", "-o", str(out)])
    assert rc == 0
    assert json.loads(out.read_text())["type"] == "FeatureCollection"


def test_export_kml(tmp_path):
    out = tmp_path / "x.kml"
    rc = run(["--offline", "export", "-c", "weather", "-f", "kml", "-o", str(out)])
    assert rc == 0
    ET.fromstring(out.read_text())


def test_export_kmz(tmp_path):
    out = tmp_path / "x.kmz"
    rc = run(["--offline", "export", "-c", "all", "-f", "kmz", "-o", str(out)])
    assert rc == 0
    z = zipfile.ZipFile(io.BytesIO(out.read_bytes()))
    assert "doc.kml" in z.namelist()


def test_export_datapackage(tmp_path):
    out = tmp_path / "sa.zip"
    rc = run(["--offline", "export", "-c", "all", "-f", "datapackage", "-o", str(out)])
    assert rc == 0
    z = zipfile.ZipFile(io.BytesIO(out.read_bytes()))
    assert "MANIFEST.xml" in z.namelist()
    ET.fromstring(z.read("MANIFEST.xml"))


def test_export_cot_dir(tmp_path):
    out = tmp_path / "cotdir"
    rc = run(["--offline", "export", "-c", "earthquakes", "-f", "cot", "-o", str(out)])
    assert rc == 0
    cots = list(out.glob("*.cot"))
    assert len(cots) >= 1
    for c in cots:
        ET.fromstring(c.read_text().split("?>", 1)[1])


def test_export_from_input_json(tmp_path):
    src = tmp_path / "ev.json"
    run(["--offline", "fetch", "earthquakes", "--out", str(src)])
    out = tmp_path / "from_input.kml"
    rc = run(["--offline", "export", "-i", str(src), "-f", "kml", "-o", str(out)])
    assert rc == 0
    ET.fromstring(out.read_text())


def test_unknown_category_rejected(capsys):
    with pytest.raises(SystemExit):
        run(["--offline", "fetch", "nonsense"])


def test_missing_subcommand_errors():
    with pytest.raises(SystemExit):
        run([])
