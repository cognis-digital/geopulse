"""Source registry. Importing this package registers every fetcher."""
from __future__ import annotations

from .base import Source, all_categories, all_sources, get_source, register  # noqa: F401

# Import each fetcher module for its @register side effect.
from . import earthquakes  # noqa: F401,E402
from . import wildfires  # noqa: F401,E402
from . import weather  # noqa: F401,E402
from . import volcanoes  # noqa: F401,E402
from . import disasters  # noqa: F401,E402
from . import aviation  # noqa: F401,E402
from . import spaceweather  # noqa: F401,E402
from . import tsunami  # noqa: F401,E402
from . import geopolitical  # noqa: F401,E402

__all__ = ["Source", "get_source", "all_sources", "all_categories", "register"]
