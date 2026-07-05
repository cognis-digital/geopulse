# Importing geopulse data into Google Earth

geopulse produces a **KMZ** (zipped KML) that opens directly in Google Earth.

## 1. Build the KMZ

```bash
geopulse export --category all --format kmz --out geopulse.kmz
# or plain KML:
geopulse export --category all --format kml --out geopulse.kml
```

## 2. KML structure

```
geopulse.kmz
└── doc.kml
    └── <Document>
        ├── <Style id="gp-earthquakes-severe"> … <IconStyle><Icon><href>…earthquake.png</href>
        ├── <Style id="gp-weather-moderate"> …
        ├── <Folder><name>earthquakes</name>
        │     └── <Placemark>
        │           <name>…</name> <styleUrl>#gp-earthquakes-severe</styleUrl>
        │           <TimeStamp><when>2026-07-03T12:00:00.000Z</when></TimeStamp>
        │           <Point><coordinates>-118.24,34.05,0</coordinates></Point>
        ├── <Folder><name>weather</name> …
        └── … one folder per category …
```

- One **`<Folder>` per category** — toggle categories on/off in the sidebar.
- One **`<Placemark>` per event**, with a per-category styled icon; severity
  scales the icon.
- `<TimeStamp>` (point-in-time events) or `<TimeSpan>` (transient events like the
  air picture and weather alerts) — drive the **time slider** to scrub history.
- Each placemark's description carries source, license, and URL.

## 3. Open it

- **Google Earth Pro (desktop):** *File → Open* → select `geopulse.kmz`, or
  double-click the file.
- **Google Earth Web (earth.google.com):** *Projects → Open → Import KML file
  from computer*.

## Notes

- Icons reference Google's hosted pushpin palette by URL, so the KMZ stays tiny
  and needs no bundled image assets while still rendering styled markers.
- KML uses `AABBGGRR` color order (not RGBA); geopulse handles this for you.
