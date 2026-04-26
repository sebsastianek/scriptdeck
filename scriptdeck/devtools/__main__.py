"""Allow ``python -m scriptdeck.devtools``."""

from __future__ import annotations

import sys

from scriptdeck.devtools.cli import main

if __name__ == "__main__":
    sys.exit(main())
