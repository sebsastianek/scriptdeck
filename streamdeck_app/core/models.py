"""Profile / Page / Key — the data the user configures and we persist."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from streamdeck_app.core.action import Action, action_from_dict


@dataclass
class Key:
    """One programmable key on a page."""

    index: int
    label: str = ""
    image_path: Path | None = None
    action: Action | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "label": self.label,
            "image_path": str(self.image_path) if self.image_path else None,
            "action": self.action.to_dict() if self.action else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Key:
        action_data = data.get("action")
        image = data.get("image_path")
        return cls(
            index=int(data["index"]),
            label=data.get("label", ""),
            image_path=Path(image) if image else None,
            action=action_from_dict(action_data) if action_data else None,
        )


@dataclass
class Page:
    """A screenful of keys."""

    name: str = "Page 1"
    keys: list[Key] = field(default_factory=list)

    def key_at(self, index: int) -> Key | None:
        for k in self.keys:
            if k.index == index:
                return k
        return None

    def upsert_key(self, key: Key) -> None:
        for i, existing in enumerate(self.keys):
            if existing.index == key.index:
                self.keys[i] = key
                return
        self.keys.append(key)

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "keys": [k.to_dict() for k in self.keys]}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Page:
        return cls(
            name=data.get("name", "Page 1"),
            keys=[Key.from_dict(k) for k in data.get("keys", [])],
        )


@dataclass
class Profile:
    """Top-level config: a named profile with one or more pages."""

    name: str = "Default"
    pages: list[Page] = field(default_factory=lambda: [Page()])
    active_page: int = 0

    def current_page(self) -> Page:
        if not self.pages:
            self.pages.append(Page())
        if self.active_page >= len(self.pages):
            self.active_page = 0
        return self.pages[self.active_page]

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "active_page": self.active_page,
            "pages": [p.to_dict() for p in self.pages],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Profile:
        return cls(
            name=data.get("name", "Default"),
            active_page=int(data.get("active_page", 0)),
            pages=[Page.from_dict(p) for p in data.get("pages", [])] or [Page()],
        )
