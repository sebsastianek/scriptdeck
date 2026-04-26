"""Built-in actions: run a script and switch profile.

Importing this module registers both action types into the core registry.
"""

from __future__ import annotations

from typing import Any

from scriptdeck.actions._paths import list_scripts, scripts_dir
from scriptdeck.actions.run_script import RunScriptAction
from scriptdeck.actions.switch_profile import SwitchProfileAction

BUILTIN_ACTION_TYPES: tuple[str, ...] = ("run_script", "switch_profile")


def describe_actions() -> list[dict[str, Any]]:
    """Metadata used by the GUI to build action editor forms.

    `options_source` on a field tells the GUI to populate a combobox from a
    live source: ``"scripts"`` lists files in the scripts directory,
    ``"profiles"`` lists current profile names.
    """
    return [
        {
            "type_name": "run_script",
            "display_name": "Run Script",
            "param_schema": {
                "script_name": {
                    "type": "str",
                    "default": "",
                    "options_source": "scripts",
                },
                "timeout": {"type": "float", "default": 60.0},
            },
        },
        {
            "type_name": "switch_profile",
            "display_name": "Switch Profile",
            "param_schema": {
                "profile_name": {
                    "type": "str",
                    "default": "",
                    "options_source": "profiles",
                },
            },
        },
    ]


__all__ = [
    "BUILTIN_ACTION_TYPES",
    "RunScriptAction",
    "SwitchProfileAction",
    "describe_actions",
    "list_scripts",
    "scripts_dir",
]
