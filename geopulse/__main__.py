"""Enable ``python -m geopulse`` on every OS (mirrors the console entry point)."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
