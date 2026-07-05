"""HTTP + cache layer (stdlib only).

Design goals:
- Offline / air-gap friendly. Every source ships a bundled SAMPLE so tests and
  demos run with zero network. When ``GEOPULSE_OFFLINE=1`` (or no network), the
  fetcher falls back to its sample instead of raising.
- Resumable. Live responses are cached to ``~/.cache/geopulse`` (override with
  ``GEOPULSE_CACHE``) keyed by URL; a subsequent run reuses the cache within TTL.
- No third-party deps: urllib only.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Optional

USER_AGENT = "geopulse/1.0 (+https://github.com/cognis-digital/geopulse) situational-awareness OSINT"
DEFAULT_TIMEOUT = 20


def offline() -> bool:
    return os.environ.get("GEOPULSE_OFFLINE", "").strip() in ("1", "true", "yes", "on")


def cache_dir() -> Path:
    d = os.environ.get("GEOPULSE_CACHE")
    if d:
        p = Path(d)
    else:
        p = Path.home() / ".cache" / "geopulse"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _cache_path(url: str) -> Path:
    key = hashlib.sha1(url.encode("utf-8")).hexdigest()
    return cache_dir() / f"{key}.cache"


class FetchError(RuntimeError):
    pass


def fetch_text(
    url: str,
    *,
    headers: Optional[dict] = None,
    timeout: int = DEFAULT_TIMEOUT,
    ttl: int = 300,
    use_cache: bool = True,
) -> str:
    """Fetch ``url`` as text, using an on-disk cache within ``ttl`` seconds.

    Raises :class:`FetchError` on network failure so callers can fall back to a
    bundled sample. Never fabricates data.
    """
    if offline():
        raise FetchError(f"offline mode; refusing network fetch of {url}")

    cp = _cache_path(url)
    if use_cache and cp.exists() and (time.time() - cp.stat().st_mtime) < ttl:
        return cp.read_text(encoding="utf-8", errors="replace")

    req_headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            if resp.headers.get("Content-Encoding") == "gzip":
                raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
            text = raw.decode("utf-8", errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as exc:
        raise FetchError(f"fetch failed for {url}: {exc}") from exc

    if use_cache:
        try:
            cp.write_text(text, encoding="utf-8")
        except OSError:
            pass
    return text


def fetch_json(url: str, **kwargs) -> dict:
    return json.loads(fetch_text(url, **kwargs))


def build_url(base: str, params: Optional[dict] = None) -> str:
    if not params:
        return base
    return base + ("&" if "?" in base else "?") + urllib.parse.urlencode(params)
