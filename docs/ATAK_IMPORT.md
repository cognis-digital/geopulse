# Importing geopulse data into ATAK

geopulse produces an **ATAK Data Package** (a "Mission Package") — a `.zip` with
a root `MANIFEST.xml` that ATAK reads to import CoT markers and a KML overlay.

## 1. Build the package

```bash
# live feeds -> package
geopulse export --category all --format datapackage --out geopulse_atak.zip

# or a single category, offline
geopulse --offline export --category earthquakes --format datapackage --out quakes.zip
```

## 2. Package layout (what's inside)

```
geopulse_atak.zip
├── MANIFEST.xml
├── geopulse-earthquakes-abcd1234/geopulse-earthquakes-abcd1234.cot
├── geopulse-weather-ef567890/geopulse-weather-ef567890.cot
├── …  (one CoT <event> per marker)
└── overlays/geopulse.kml
```

`MANIFEST.xml`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<MissionPackageManifest version="2">
  <Configuration>
    <Parameter name="uid" value="geopulse-demo"/>
    <Parameter name="name" value="geopulse SA"/>
    <Parameter name="onReceiveDelete" value="false"/>
  </Configuration>
  <Contents>
    <Content ignore="false" zipEntry="geopulse-earthquakes-abcd1234/geopulse-earthquakes-abcd1234.cot">
      <Parameter name="uid" value="geopulse-earthquakes-abcd1234"/>
      <Parameter name="name" value="M5.5 - 10km SE of Somewhere"/>
    </Content>
    <!-- … one <Content> per file, including overlays/geopulse.kml … -->
  </Contents>
</MissionPackageManifest>
```

## 3. Get it onto the device

- **File transfer:** copy to `sdcard/atak/tools/datapackage/` (ATAK auto-detects
  packages dropped here), or anywhere accessible and import manually.
- **TAK Server:** publish the package to a mission for team sync (out of scope
  for geopulse, which just produces the artifact).

## 4. Import in ATAK

1. Open ATAK.
2. **☰ (menu) → Import Manager**.
3. Choose **Local SD** and select `geopulse_atak.zip`.
4. Markers appear on the map. Tap one to see its remarks (source + license).
5. The KML overlay is available under **Overlay Manager**.

## Marker semantics

- Type codes are benign SA markers (see the README mapping); aviation uses a
  **friendly** civil-air atom (`a-f-A-C`). No hostile/suspect affiliations.
- Color follows severity (green→red). `stale` bounds how long ATAK keeps a
  marker (short for the transient air picture, longer for hazards).
