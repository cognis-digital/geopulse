# geopulse

**Open situational-awareness data engine.** geopulse pulls **real, public** feeds
across many domains — earthquakes, wildfires, severe weather, volcanoes,
disasters, aviation (ADS-B), space weather, tsunami, and geopolitical OSINT —
normalizes them into a single event model, and **exports them into formats you
can import directly into [ATAK](https://tak.gov/) (Android Team Awareness Kit)
and [Google Earth](https://earth.google.com/).**

Viewers like worldmonitor.app show you a live map. geopulse's edge is the other
half of the problem: **making the data portable** — a valid Cursor-on-Target
stream, an ATAK Data Package, or a Google Earth KMZ that drops straight into the
tools operators and responders already use.

> **Scope: DEFENSIVE situational awareness / disaster response / force protection
> / OSINT only.** geopulse produces benign awareness/sensor/alert markers. It does
> **not** do targeting, weapons, fire-control, or any kill-chain function. CoT
> events use friendly/neutral awareness type codes — never hostile-affiliation
> atoms for engagement. A guardrail test (`tests/test_scope.py`) enforces this in
> code.

---

## Why it exists

The public-feed ecosystem is rich but fragmented: USGS speaks GeoJSON, NWS speaks
CAP, GDACS speaks GeoRSS, FIRMS speaks CSV, OpenSky speaks a positional array.
None of them speak **CoT** or produce an **ATAK Data Package**, and getting any
of them into Google Earth cleanly (folders, styles, timestamps) is manual work.

geopulse is the adapter layer:

```
 public feeds  ─┐
   (9 sources)  ├─►  normalized Event  ─►  exporters  ─►  CoT / ATAK DP / KML / KMZ / GeoJSON
                ┘        (model.py)
```

## Install

**Prerequisites:** Python **3.10+** (3.10 / 3.11 / 3.12 are CI-tested) and `git`.
geopulse has **no third-party dependencies** — the core is pure standard library
(`urllib` + `xml` + `zipfile`). No compilers, no build tools.

The installers create an isolated virtualenv at `./.venv`, install geopulse in
editable mode, verify the CLI, and print next steps. They are idempotent — safe
to re-run.

<details open><summary><b>Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/cognis-digital/geopulse
cd geopulse
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\.venv\Scripts\Activate.ps1
geopulse list-sources
```
</details>

<details><summary><b>macOS</b></summary>

```bash
git clone https://github.com/cognis-digital/geopulse
cd geopulse
./install.sh
. .venv/bin/activate
geopulse list-sources
```
</details>

<details><summary><b>Linux</b></summary>

```bash
git clone https://github.com/cognis-digital/geopulse
cd geopulse
./install.sh
. .venv/bin/activate
geopulse list-sources
```
</details>

<details><summary><b>Docker</b></summary>

```bash
docker build -t geopulse:local .
docker run --rm geopulse:local list-sources
# export an ATAK data package to the current directory (offline by default):
docker run --rm -v "$PWD:/out" geopulse:local --offline export -c all -f datapackage -o /out/sa.zip
```
</details>

<details><summary><b>pip / pipx (any OS, no clone)</b></summary>

```bash
pip install "git+https://github.com/cognis-digital/geopulse.git"
pipx install "git+https://github.com/cognis-digital/geopulse.git"   # isolated CLI
```
</details>

**Make targets** (Linux/macOS/Windows with GNU make): `make install` · `make test`
· `make demo` · `make lint` · `make clean` · `make docker`.

**Run it:** after install the `geopulse` command is on your PATH inside the venv.
`python -m geopulse <cmd>` works everywhere too (handy on Windows if `Scripts\`
isn't on PATH). Set `GEOPULSE_OFFLINE=1` (or pass `--offline`) to run purely from
bundled samples with no network.

## Quick start

```bash
# What's wired, and under what license?
geopulse list-sources

# One command: live feeds -> an ATAK Data Package
geopulse export --category all --format datapackage --out sa.zip

# One command: live feeds -> a Google Earth KMZ
geopulse export --category all --format kmz --out sa.kmz

# A single category, offline (bundled sample), as Cursor-on-Target files
geopulse --offline export --category earthquakes --format cot --out cot/

# Fetch raw normalized events for your own pipeline
geopulse pull-all --out events.json
```

Everything works **offline**. Each source ships a small **bundled sample** (real
feed schema), so tests, demos, and `--offline` runs need no network. When online,
`fetch`/`export` hit the real endpoints and fall back to the sample only if an
endpoint is unreachable. **geopulse never fabricates data.**

## Categories × Sources × Licenses

| Category | Source | Endpoint | License / Terms |
|---|---|---|---|
| earthquakes | USGS Earthquake Hazards Program | `earthquake.usgs.gov/.../summary/all_day.geojson` | Public Domain (USGS / U.S. Gov work) |
| wildfires | NASA FIRMS (VIIRS S-NPP NRT) | `firms.modaps.eosdis.nasa.gov/api/area/csv/...` | NASA open data, free (attribution). Live Area API needs a free `MAP_KEY` → set `GEOPULSE_FIRMS_KEY`; key-optional archives also exist |
| weather | NOAA / NWS Alerts (CAP) | `api.weather.gov/alerts/active` | Public Domain (NOAA) |
| volcanoes | USGS Volcano Hazards Program (+ Smithsonian GVP ref) | `volcanoes.usgs.gov/vsc/api/volcanoApi/elevated` | Public Domain (USGS); GVP attribution requested |
| disasters | GDACS (Global Disaster Alert & Coordination System) | `gdacs.org/xml/rss.xml` | Free use with attribution (JRC EC / UN OCHA) |
| aviation | OpenSky Network (ADS-B) | `opensky-network.org/api/states/all` | Free for non-commercial/research use (attribution) |
| spaceweather | NOAA SWPC | `services.swpc.noaa.gov/products/alerts.json` | Public Domain (NOAA) |
| tsunami | NOAA NWS Tsunami Warning System (PTWC/NTWC) | `api.weather.gov/alerts/active?event=Tsunami...` | Public Domain (NOAA) |
| geopolitical | GDELT Project (geolocated OSINT news) | `api.gdeltproject.org/api/v2/geo/geo` | Open data, free with attribution |

**On licensing:** geopulse links to and attributes each source; it caches fetched
data locally under `~/.cache/geopulse` (override with `GEOPULSE_CACHE`) but does
**not** bundle or redistribute any licensed dataset. In particular it deliberately
uses **GDELT (open)** for OSINT event geolocation and **does not** use ACLED,
which is licensed. Add new sources only if they are public / openly licensed, and
attribute their terms in this table and in `Source.license`.

## The normalized `Event`

Every fetcher emits `geopulse.model.Event`:

| field | meaning |
|---|---|
| `id` | **deterministic** SHA1-derived id (`geopulse-<category>-<hash>`) so re-runs de-duplicate |
| `category` | one of the nine canonical categories |
| `lat`, `lon` | WGS84 decimal degrees |
| `time` | event time, **aware UTC** |
| `severity` | coarse ordinal: `info < minor < moderate < severe < extreme` |
| `title`, `description` | human text |
| `attrs` | source-specific extras (magnitude, FRP, callsign, alert level, …) |
| `source`, `source_url`, `license` | provenance, carried into every export |

## Exporters

| Format | File | What you get |
|---|---|---|
| **Cursor-on-Target 2.0** | `export/cot.py` | Well-formed `<event>` XML with `version/type/time/start/stale/uid`, `<point>`, `<detail>`(`contact`/`remarks`/`color` + provenance). Benign SA type codes only. |
| **ATAK Data Package** | `export/datapackage.py` | A `.zip` with a root `MANIFEST.xml` (`MissionPackageManifest` v2), one `<uid>/<uid>.cot` per event, and an `overlays/geopulse.kml` overlay. Imports directly into ATAK. |
| **KML / KMZ** | `export/kml.py` | `<Folder>` per category, `<Placemark>` per event with `<TimeStamp>`/`<TimeSpan>`, per-category `<Style>` + icons. KMZ = `zip(doc.kml)`. Opens in Google Earth. |
| **GeoJSON** | `export/geojson.py` | `FeatureCollection` for any GIS/web-map consumer. |

### Benign CoT type mapping

| Category | CoT type | Meaning |
|---|---|---|
| aviation | `a-f-A-C` | atom, **friendly**, Air, Civil (awareness air picture) |
| earthquakes, volcanoes, disasters, tsunami | `b-m-p-s-m` | neutral sensor/hazard marker |
| wildfires | `b-r-f-h-c` | hazard (fire hotspot) advisory marker |
| weather | `b-w-p` | weather advisory point |
| spaceweather | `b-m-p-i` | informational marker |
| geopolitical | `b-m-p-s-p` | OSINT awareness sensor point |

No `a-h-*` (hostile) or `a-s-*` (suspect) affiliations are ever emitted.

## Import into ATAK

1. Build a package: `geopulse export --category all --format datapackage --out geopulse_atak.zip`
2. Copy `geopulse_atak.zip` to the device (e.g. `sdcard/atak/tools/datapackage/`
   or transfer via any file share).
3. In ATAK: **☰ → Import Manager → Local SD** → select `geopulse_atak.zip`
   (ATAK also auto-detects packages dropped into the `datapackage` folder).
4. Markers appear on the map, one per event, colored by severity, with the KML
   overlay available under **Overlay Manager**. Each marker's remarks carry the
   source + license attribution.

Prefer a live CoT feed? `export --format cot --out cot/` writes one `.cot`
document per event that any CoT-capable client can ingest.

## Import into Google Earth

1. Build a KMZ: `geopulse export --category all --format kmz --out geopulse.kmz`
2. **Google Earth Pro (desktop):** *File → Open* → select `geopulse.kmz`
   (or double-click it).
3. **Google Earth Web:** *Projects → Open → Import KML file*.
4. You get one folder per category, each with styled, time-stamped placemarks.
   Use the time slider to scrub through event times.

## Package structure (what ATAK reads)

```
geopulse_atak.zip
├── MANIFEST.xml                 <MissionPackageManifest version="2"> … </>
├── <uid-1>/<uid-1>.cot          one CoT <event> per marker
├── <uid-2>/<uid-2>.cot
├── …
└── overlays/geopulse.kml        KML overlay (folders + styles)
```

```
geopulse.kmz
└── doc.kml                      <Document> → <Style> per category → <Folder> per category → <Placemark> per event
```

## CLI reference

```
geopulse list-sources [--json]
geopulse fetch <category> [--out FILE]
geopulse pull-all [--out FILE]
geopulse export --category <cat|all> --format <cot|datapackage|kml|kmz|geojson>
                [--out FILE|DIR|-] [--input events.json]
geopulse --offline ...          # never touch the network; use samples
```

Env: `GEOPULSE_OFFLINE=1`, `GEOPULSE_CACHE=<dir>`, `GEOPULSE_FIRMS_KEY=<key>`,
`GEOPULSE_GDELT_QUERY=<query>`.

## Demos

`demos/` contains a runnable demo per category plus two headline end-to-end demos
(`demo_atak_datapackage.py`, `demo_google_earth_kmz.py`). Run the whole matrix
(9 categories × 5 formats + 2 headline flows) offline:

```bash
python demos/run_all.py       # writes validated artifacts to demos/out/
```

## Tests

```bash
pytest -q
```

117+ tests cover the model, every fetcher's sample parsing, CoT/KML/KMZ/Data
Package validity (all parse against the XML/KML schema and zip structure), the
CLI, the demos, and the defensive-scope guardrails. CI runs them on Python
3.10–3.12, fully offline.

## Adding a source

1. Add `geopulse/sources/<category>.py` subclassing `Source`, set metadata
   (`category/name/url/fetch_url/license/license_note/sample_file`), implement
   `parse(text) -> List[Event]`, decorate with `@register`.
2. Drop a small **real-schema** sample in `samples/`.
3. Import it in `geopulse/sources/__init__.py`.
4. Tests auto-discover it (they iterate the registry).

## License

[COCL-1.0](LICENSE) — Cognis Open Collaboration License. See `LICENSE`.

## Attribution & disclaimer

Data belongs to its providers (USGS, NASA, NOAA/NWS, JRC/UN OCHA, OpenSky, GDELT)
under the terms in the table above; attribute them when you publish derived
products. See `DISCLAIMER.md`. geopulse is an awareness/response tool and must not
be used for targeting or weapon employment.
