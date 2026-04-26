"""Resolve and enumerate the shared scripts directory."""

from __future__ import annotations

import os
from pathlib import Path


def scripts_dir() -> Path:
    """Return the user's scripts directory, creating it if missing."""
    if os.name == "posix" and Path("~/Library").expanduser().exists():
        base = Path("~/Library/Application Support/scriptdeck/scripts").expanduser()
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
        base = Path(xdg).expanduser() / "scriptdeck/scripts"
    base.mkdir(parents=True, exist_ok=True)
    return base


def list_scripts() -> list[str]:
    """Filenames in `scripts_dir()`, sorted alphabetically. Hidden files excluded."""
    d = scripts_dir()
    return sorted(p.name for p in d.iterdir() if p.is_file() and not p.name.startswith("."))
