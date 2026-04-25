"""Allow ``python -m streamdeck_app.devtools``."""

from __future__ import annotations

import sys

from streamdeck_app.devtools.cli import main

if __name__ == "__main__":
    sys.exit(main())
