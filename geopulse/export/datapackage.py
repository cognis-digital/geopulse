"""ATAK Data Package exporter.

An ATAK Data Package ("Mission Package") is a ZIP whose root contains a
``MANIFEST.xml`` describing its contents. ATAK reads the manifest to import the
enclosed CoT markers and any KML overlay.

MANIFEST.xml structure ATAK expects:

    <MissionPackageManifest version="2">
      <Configuration>
        <Parameter name="uid" value="<package-uid>"/>
        <Parameter name="name" value="<display name>"/>
        <Parameter name="onReceiveDelete" value="false"/>
      </Configuration>
      <Contents>
        <Content ignore="false" zipEntry="<path in zip>">
          <Parameter name="uid" value="<content uid>"/>
          <Parameter name="name" value="<file name>"/>
        </Content>
        ...
      </Contents>
    </MissionPackageManifest>

We place each event's CoT under ``<uid>/<uid>.cot`` (ATAK convention: one CoT
per subfolder named by uid) and include a KML overlay at ``overlays/geopulse.kml``.
"""
from __future__ import annotations

import io
import uuid
import xml.etree.ElementTree as ET
import zipfile
from typing import List, Optional

from ..model import Event
from .cot import event_to_cot
from .kml import events_to_kml


def build_manifest(package_uid: str, package_name: str, contents: List[dict]) -> str:
    """contents: list of {'zip_entry','uid','name'}"""
    root = ET.Element("MissionPackageManifest", {"version": "2"})
    config = ET.SubElement(root, "Configuration")
    ET.SubElement(config, "Parameter", {"name": "uid", "value": package_uid})
    ET.SubElement(config, "Parameter", {"name": "name", "value": package_name})
    ET.SubElement(config, "Parameter", {"name": "onReceiveDelete", "value": "false"})
    contents_el = ET.SubElement(root, "Contents")
    for c in contents:
        content = ET.SubElement(
            contents_el, "Content", {"ignore": "false", "zipEntry": c["zip_entry"]}
        )
        ET.SubElement(content, "Parameter", {"name": "uid", "value": c["uid"]})
        ET.SubElement(content, "Parameter", {"name": "name", "value": c["name"]})
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode")


def events_to_datapackage(
    events: List[Event],
    package_name: str = "geopulse SA",
    package_uid: Optional[str] = None,
    include_kml: bool = True,
) -> bytes:
    """Return the bytes of an ATAK Data Package ``.zip``.

    Deterministic when ``package_uid`` is supplied (tests pass a fixed uid).
    """
    if package_uid is None:
        package_uid = "geopulse-" + uuid.uuid4().hex[:12]

    contents: List[dict] = []
    files: List[tuple] = []  # (zip_entry, data:str|bytes)

    for e in events:
        entry = f"{e.id}/{e.id}.cot"
        files.append((entry, event_to_cot(e)))
        contents.append({"zip_entry": entry, "uid": e.id, "name": (e.title or e.id)[:100]})

    if include_kml and events:
        kml_entry = "overlays/geopulse.kml"
        files.append((kml_entry, events_to_kml(events, name=package_name)))
        contents.append(
            {"zip_entry": kml_entry, "uid": package_uid + "-kml", "name": "geopulse.kml"}
        )

    manifest = build_manifest(package_uid, package_name, contents)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # ATAK expects MANIFEST.xml at the archive root.
        zf.writestr("MANIFEST.xml", manifest)
        for entry, data in files:
            zf.writestr(entry, data)
    return buf.getvalue()
