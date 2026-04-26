"""Built-in action catalog.

Importing this package registers all built-in action types.
"""

from __future__ import annotations

from typing import Any

# Side-effect imports: register all built-in actions.
from scriptdeck.actions.applescript import AppleScriptAction
from scriptdeck.actions.delay import DelayAction
from scriptdeck.actions.keystroke import KeystrokeAction
from scriptdeck.actions.multi import MultiAction
from scriptdeck.actions.noop import NoOpAction
from scriptdeck.actions.shell import ShellCommandAction
from scriptdeck.actions.url import OpenURLAction

BUILTIN_ACTION_TYPES: tuple[str, ...] = (
    "shell",
    "open_url",
    "keystroke",
    "applescript",
    "delay",
    "noop",
    "multi",
)

# Human-friendly display names.
_DISPLAY_NAMES: dict[str, str] = {
    "shell": "Shell Command",
    "open_url": "Open URL",
    "keystroke": "Keystroke",
    "applescript": "AppleScript",
    "delay": "Delay",
    "noop": "No Operation",
    "multi": "Multi Action",
}

# Parameter schemas for GUI form building.
_PARAM_SCHEMAS: dict[str, dict[str, dict[str, Any]]] = {
    "shell": {
        "command": {"type": "str", "default": None},
        "shell": {"type": "bool", "default": True},
        "timeout": {"type": "float", "default": 30.0},
    },
    "open_url": {
        "url": {"type": "str", "default": None},
    },
    "keystroke": {
        "keys": {"type": "str", "default": None},
    },
    "applescript": {
        "script": {"type": "str", "default": None},
    },
    "delay": {
        "seconds": {"type": "float", "default": None},
    },
    "noop": {},
    "multi": {
        "actions": {"type": "list", "default": []},
    },
}


def describe_actions() -> list[dict[str, Any]]:
    """Return metadata for every built-in action so the GUI can build forms.

    Each entry is a dict with ``type_name``, ``display_name``, and ``param_schema``.
    """
    return [
        {
            "type_name": type_name,
            "display_name": _DISPLAY_NAMES.get(type_name, type_name),
            "param_schema": _PARAM_SCHEMAS.get(type_name, {}),
        }
        for type_name in BUILTIN_ACTION_TYPES
    ]
