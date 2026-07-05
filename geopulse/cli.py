"""geopulse command-line interface (stdlib argparse).

Commands:
  list-sources                 List wired categories, endpoints, licenses.
  fetch <category>             Fetch one category -> events JSON (or file).
  pull-all                     Fetch every category -> combined events JSON.
  export --format ... --out    Fetch (or read) + export to cot/datapackage/kml/kmz/geojson.

Examples:
  geopulse list-sources
  geopulse fetch earthquakes --out quakes.json
  geopulse export --category earthquakes --format kmz --out quakes.kmz
  geopulse export --category all --format datapackage --out sa.zip
  GEOPULSE_OFFLINE=1 geopulse export --category weather --format cot --out alerts/
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List

from .model import Event, dump_events, load_events
from .sources import all_categories, all_sources, get_source
from .export import (
    events_to_cot_documents,
    events_to_datapackage,
    events_to_geojson_str,
    events_to_kml,
    events_to_kmz,
)


def _collect(category: str, *, allow_network: bool) -> List[Event]:
    if category == "all":
        events: List[Event] = []
        for src in all_sources():
            events.extend(src.fetch(allow_network=allow_network))
        return events
    return get_source(category).fetch(allow_network=allow_network)


def cmd_list_sources(args: argparse.Namespace) -> int:
    rows = [s.meta() for s in all_sources()]
    if args.json:
        print(json.dumps(rows, indent=2))
        return 0
    for r in rows:
        print(f"[{r['category']}] {r['name']}")
        print(f"    endpoint: {r['fetch_url']}")
        print(f"    license : {r['license']}")
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    events = _collect(args.category, allow_network=not args.offline)
    out = dump_events(events)
    _write_text(args.out, out)
    print(f"fetched {len(events)} events for '{args.category}'"
          f"{' -> ' + args.out if args.out else ''}", file=sys.stderr)
    return 0


def cmd_pull_all(args: argparse.Namespace) -> int:
    events = _collect("all", allow_network=not args.offline)
    _write_text(args.out, dump_events(events))
    print(f"pulled {len(events)} events across {len(all_categories())} categories"
          f"{' -> ' + args.out if args.out else ''}", file=sys.stderr)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    if args.input:
        events = load_events(Path(args.input).read_text(encoding="utf-8"))
    else:
        events = _collect(args.category, allow_network=not args.offline)

    fmt = args.format
    out = args.out

    if fmt == "geojson":
        _write_text(out, events_to_geojson_str(events))
    elif fmt == "kml":
        _write_text(out, events_to_kml(events))
    elif fmt == "kmz":
        _write_bytes(out, events_to_kmz(events))
    elif fmt == "datapackage":
        _write_bytes(out, events_to_datapackage(events, package_name=f"geopulse {args.category}"))
    elif fmt == "cot":
        docs = events_to_cot_documents(events)
        if out and (out.endswith("/") or Path(out).is_dir() or "." not in Path(out).name):
            d = Path(out)
            d.mkdir(parents=True, exist_ok=True)
            for e, doc in zip(events, docs):
                (d / f"{e.id}.cot").write_text(doc, encoding="utf-8")
            print(f"wrote {len(docs)} CoT files to {d}/", file=sys.stderr)
            return 0
        # Single concatenated stream / stdout.
        joined = "\n".join(docs)
        _write_text(out, joined)
    else:  # pragma: no cover - argparse restricts choices
        print(f"unknown format {fmt}", file=sys.stderr)
        return 2

    print(f"exported {len(events)} events as {fmt}"
          f"{' -> ' + out if out else ''}", file=sys.stderr)
    return 0


def _write_text(out, text: str) -> None:
    if not out or out == "-":
        sys.stdout.write(text + ("\n" if not text.endswith("\n") else ""))
        return
    p = Path(out)
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _write_bytes(out, data: bytes) -> None:
    if not out or out == "-":
        sys.stdout.buffer.write(data)
        return
    p = Path(out)
    if p.parent and not p.parent.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)


def build_parser() -> argparse.ArgumentParser:
    cats = all_categories()
    p = argparse.ArgumentParser(prog="geopulse", description=__doc__.splitlines()[0])
    p.add_argument("--offline", action="store_true",
                   help="never hit the network; use bundled samples")
    sub = p.add_subparsers(dest="cmd", required=True)

    ls = sub.add_parser("list-sources", help="list wired sources + licenses")
    ls.add_argument("--json", action="store_true")
    ls.set_defaults(func=cmd_list_sources)

    f = sub.add_parser("fetch", help="fetch one category")
    f.add_argument("category", choices=cats)
    f.add_argument("--out", "-o", default=None)
    f.set_defaults(func=cmd_fetch)

    pa = sub.add_parser("pull-all", help="fetch every category")
    pa.add_argument("--out", "-o", default=None)
    pa.set_defaults(func=cmd_pull_all)

    ex = sub.add_parser("export", help="export events to a portable format")
    ex.add_argument("--category", "-c", default="all", choices=cats + ["all"])
    ex.add_argument("--format", "-f", required=True,
                    choices=["cot", "datapackage", "kml", "kmz", "geojson"])
    ex.add_argument("--out", "-o", default=None, help="output file/dir ('-' for stdout)")
    ex.add_argument("--input", "-i", default=None,
                    help="read events JSON instead of fetching")
    ex.set_defaults(func=cmd_export)

    return p


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    # Honor env offline too.
    if os.environ.get("GEOPULSE_OFFLINE", "").strip() in ("1", "true", "yes", "on"):
        args.offline = True
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
