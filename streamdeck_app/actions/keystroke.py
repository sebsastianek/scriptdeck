"""Keystroke action using pynput."""

from __future__ import annotations

from typing import Any

from streamdeck_app.core.action import Action, ActionExecutionError, register_action

# Mapping of common key names to pynput Key attribute names.
_KEY_NAME_MAP: dict[str, str] = {
    "cmd": "cmd",
    "command": "cmd",
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "option": "alt",
    "shift": "shift",
    "fn": "fn",
    "tab": "tab",
    "space": "space",
    "enter": "enter",
    "return": "return",
    "esc": "esc",
    "escape": "esc",
    "backspace": "backspace",
    "delete": "delete",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
    "home": "home",
    "end": "end",
    "pageup": "page_up",
    "page_up": "page_up",
    "pagedown": "page_down",
    "page_down": "page_down",
    "f1": "f1",
    "f2": "f2",
    "f3": "f3",
    "f4": "f4",
    "f5": "f5",
    "f6": "f6",
    "f7": "f7",
    "f8": "f8",
    "f9": "f9",
    "f10": "f10",
    "f11": "f11",
    "f12": "f12",
}


def _resolve_key(name: str) -> Any:
    """Resolve a key name to a pynput Key or KeyCode."""
    from pynput.keyboard import Key

    mapped = _KEY_NAME_MAP.get(name.lower(), name.lower())
    key = getattr(Key, mapped, None)
    if key is not None:
        return key
    # Single character fallback
    if len(mapped) == 1:
        from pynput.keyboard import KeyCode

        return KeyCode.from_char(mapped)
    raise ActionExecutionError(f"Unknown key: {name!r}")


@register_action
class KeystrokeAction(Action):
    """Send a key combination string like 'cmd+shift+4'."""

    type_name = "keystroke"

    def __init__(self, keys: str) -> None:
        if not keys:
            raise ValueError("keys must be non-empty")
        self.keys = keys

    def execute(self) -> None:
        from pynput.keyboard import Controller

        parts = [p.strip() for p in self.keys.split("+")]
        if not parts:
            raise ActionExecutionError("empty keystroke")

        resolved = [_resolve_key(p) for p in parts]
        controller = Controller()

        # Press all modifiers / keys in order, release in reverse.
        for key in resolved:
            controller.press(key)
        for key in reversed(resolved):
            controller.release(key)

    def _params(self) -> dict[str, Any]:
        return {"keys": self.keys}

    @classmethod
    def from_params(cls, params: dict[str, Any]) -> KeystrokeAction:
        return cls(keys=params["keys"])
