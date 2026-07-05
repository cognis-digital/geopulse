#!/usr/bin/env python3
"""Demo: GDELT OSINT -> KMZ + ATAK Data Package (offline sample)."""
import os, sys
from pathlib import Path
os.environ.setdefault('GEOPULSE_OFFLINE', '1')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from geopulse.sources import get_source
from geopulse.export import events_to_kmz, events_to_datapackage
OUT = Path(__file__).resolve().parent / 'out'; OUT.mkdir(exist_ok=True)
def main() -> int:
    ev = get_source('geopolitical').fetch(allow_network=True)
    (OUT / 'geopolitical.kmz').write_bytes(events_to_kmz(ev, name='geopulse geopolitical'))
    (OUT / 'geopolitical_atak.zip').write_bytes(events_to_datapackage(ev, package_name='geopulse geopolitical', package_uid='geopulse-geopolitical'))
    print('geopolitical: %d events -> KMZ + ATAK package' % len(ev))
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
