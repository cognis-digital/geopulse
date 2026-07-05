# Architecture

```
                 ┌──────────────────────────────────────────────┐
   public feeds  │  geopulse/sources/*.py   (one Source per cat)  │
  (USGS, NWS,    │   fetch() ── live urllib ──► parse()           │
   GDACS, FIRMS, │        └─ offline/unreachable ─► bundled sample│
   OpenSky, …)   └───────────────────────┬──────────────────────┘
                                          │  List[Event]
                          ┌───────────────▼───────────────┐
                          │   geopulse/model.py            │
                          │   Event (normalized, det. id)  │
                          └───────────────┬───────────────┘
                                          │
         ┌──────────────┬─────────────────┼─────────────────┬───────────────┐
         ▼              ▼                 ▼                 ▼               ▼
    export/cot.py  export/datapackage  export/kml.py   export/kml.py   export/geojson.py
      CoT 2.0        ATAK .zip           KML             KMZ            FeatureCollection
```

## Layers

- **fetch.py** — stdlib HTTP with an on-disk cache (`~/.cache/geopulse`, TTL) and
  a hard offline switch (`GEOPULSE_OFFLINE`). Raises `FetchError` on failure so
  callers fall back to samples. Handles gzip. No third-party deps.

- **sources/** — one `Source` subclass per category. `fetch()` is shared: it
  tries the live endpoint (unless offline) and falls back to the bundled sample,
  running the *same* `parse()` either way. A registry (`@register`) lets the CLI,
  tests, and demos iterate all sources generically.

- **model.py** — `Event` dataclass. Coerces types, forces aware-UTC time,
  clamps severity, and computes a **deterministic** id from stable content so
  repeated exports de-duplicate and markers update in place. Also owns
  robust time parsing across ISO/epoch/RSS formats.

- **export/** — pure functions `List[Event] -> bytes|str`. Each is independently
  testable and has no network or filesystem side effects (the CLI owns I/O).

- **cli.py** — argparse front-end. `--offline` and env drive network behavior;
  writers handle file/dir/stdout and binary vs text.

## Design choices

- **Offline-first.** Every source ships a real-schema sample. Tests and CI run
  with `GEOPULSE_OFFLINE=1`, so a flaky or rate-limited endpoint never breaks the
  build, and nothing is ever fabricated.
- **Determinism.** Fixed ids + a fixed `package_uid` make Data Packages and CoT
  byte-reproducible, which the tests assert.
- **Provenance everywhere.** `source`/`source_url`/`license` ride through into
  CoT `<detail>`, KML descriptions, and GeoJSON properties.
- **Scope in code.** `tests/test_scope.py` fails the build on hostile CoT
  affiliations or targeting terminology in the source tree.
