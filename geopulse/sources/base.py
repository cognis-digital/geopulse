"""Base class + registry for category fetchers."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Type

from ..model import Event

SAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "samples"

_REGISTRY: "Dict[str, Type[Source]]" = {}


def register(cls: "Type[Source]") -> "Type[Source]":
    _REGISTRY[cls.category] = cls
    return cls


def get_source(category: str) -> "Source":
    if category not in _REGISTRY:
        raise KeyError(f"unknown category '{category}'. known: {sorted(_REGISTRY)}")
    return _REGISTRY[category]()


def all_categories() -> List[str]:
    return sorted(_REGISTRY)


def all_sources() -> "List[Source]":
    return [_REGISTRY[c]() for c in all_categories()]


class Source:
    """A public-feed fetcher for one category.

    Subclasses set metadata and implement :meth:`parse`. :meth:`fetch` handles
    network + offline fallback to the bundled sample; both paths run the same
    :meth:`parse` so tests exercise real parsing without a network.
    """

    category: str = ""
    name: str = ""
    url: str = ""            # human-facing feed / homepage
    fetch_url: str = ""      # machine endpoint actually queried
    license: str = ""
    license_note: str = ""
    sample_file: str = ""    # basename under samples/

    # --- to be overridden ---
    def endpoint(self) -> str:
        return self.fetch_url

    def parse(self, text: str) -> List[Event]:  # pragma: no cover - abstract
        raise NotImplementedError

    # --- shared machinery ---
    def sample_path(self) -> Path:
        return SAMPLES_DIR / self.sample_file

    def load_sample(self) -> str:
        return self.sample_path().read_text(encoding="utf-8")

    def parse_sample(self) -> List[Event]:
        return self.parse(self.load_sample())

    def fetch(self, *, allow_network: bool = True, ttl: int = 300) -> List[Event]:
        """Return events, falling back to the bundled sample when offline
        or when the live endpoint is unreachable. Never fabricates."""
        from ..fetch import fetch_text, FetchError, offline

        if allow_network and not offline():
            try:
                text = fetch_text(self.endpoint(), ttl=ttl)
                return self.parse(text)
            except FetchError:
                pass  # fall through to sample
        return self.parse_sample()

    def meta(self) -> dict:
        return {
            "category": self.category,
            "name": self.name,
            "url": self.url,
            "fetch_url": self.endpoint(),
            "license": self.license,
            "license_note": self.license_note,
            "sample_file": self.sample_file,
        }
