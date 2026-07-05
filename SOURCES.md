# Sources & attribution

geopulse aggregates **public / openly-licensed** feeds only. Each is linked and
attributed here and in code (`Source.license`). geopulse does **not** bundle or
redistribute licensed datasets; it links, attributes, and caches fetched data
locally.

| Category | Provider | Feed | Terms |
|---|---|---|---|
| earthquakes | U.S. Geological Survey (USGS) | https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php | Public domain (U.S. Government work); attribution requested |
| wildfires | NASA FIRMS | https://firms.modaps.eosdis.nasa.gov/ | NASA open data; free; attribution requested. Live Area API needs a free MAP_KEY |
| weather | NOAA / National Weather Service | https://api.weather.gov/alerts/active | Public domain (U.S. Government work) |
| volcanoes | USGS Volcano Hazards Program; Smithsonian Global Volcanism Program (reference) | https://volcanoes.usgs.gov/ | USGS public domain; GVP attribution requested |
| disasters | GDACS — Global Disaster Alert and Coordination System (JRC European Commission / UN OCHA) | https://www.gdacs.org/xml/rss.xml | Free use with attribution |
| aviation | OpenSky Network | https://opensky-network.org/ | Free for non-commercial / research use with attribution |
| spaceweather | NOAA Space Weather Prediction Center | https://services.swpc.noaa.gov/ | Public domain (U.S. Government work) |
| tsunami | NOAA NWS Tsunami Warning System (PTWC / NTWC) | https://www.tsunami.gov/ | Public domain (U.S. Government work) |
| geopolitical | The GDELT Project | https://www.gdeltproject.org/ | Open data; free with attribution |

## Deliberately excluded

- **ACLED** — high-quality conflict-event data, but **licensed**. geopulse uses
  the open **GDELT** project for OSINT event geolocation instead, and does not
  bundle or redistribute ACLED.

## Adding a source

Only add sources that are public or openly licensed. Record the provider, feed
URL, and exact terms both here and in the new `Source` subclass. Do not commit
raw bulk provider data to the repo — the bundled `samples/` are small,
schema-representative excerpts for offline testing/demo only.
