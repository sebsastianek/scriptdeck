"""ProfileStore: load/save profiles as JSON on disk.

Default location: `~/Library/Application Support/streamdeck-app/profiles.json` on macOS.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Iterable
from pathlib import Path

from streamdeck_app.core.device import DeviceLayout
from streamdeck_app.core.models import Key, Page, Profile


def default_profiles_path() -> Path:
    """Conventional location on macOS; falls back to XDG-ish dir elsewhere."""
    if os.name == "posix" and Path("~/Library").expanduser().exists():
        base = Path("~/Library/Application Support/streamdeck-app").expanduser()
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME") or "~/.config"
        base = Path(xdg).expanduser() / "streamdeck-app"
    return base / "profiles.json"


class ProfileStore:
    """JSON-backed collection of profiles with one marked active."""

    def __init__(self, path: Path | None = None) -> None:
        self.path: Path = path if path is not None else default_profiles_path()

    def load(self) -> tuple[list[Profile], int]:
        """Return (profiles, active_index). If no file exists, returns ([], 0)."""
        if not self.path.exists():
            return [], 0
        with self.path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        profiles = [Profile.from_dict(p) for p in data.get("profiles", [])]
        active = int(data.get("active", 0))
        if profiles and not 0 <= active < len(profiles):
            active = 0
        return profiles, active

    def save(self, profiles: Iterable[Profile], active: int = 0) -> None:
        """Atomic write."""
        profiles_list = list(profiles)
        payload = {
            "active": active if profiles_list and 0 <= active < len(profiles_list) else 0,
            "profiles": [p.to_dict() for p in profiles_list],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".profiles-", suffix=".json", dir=self.path.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, sort_keys=False)
                f.write("\n")
            os.replace(tmp_name, self.path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise

    @staticmethod
    def default_profile_for(layout: DeviceLayout, name: str = "Default") -> Profile:
        """Build an empty profile sized to a given device layout."""
        keys = [Key(index=i) for i in range(layout.key_count)]
        return Profile(name=name, pages=[Page(name="Page 1", keys=keys)])
