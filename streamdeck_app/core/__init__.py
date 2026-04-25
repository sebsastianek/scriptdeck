"""Core domain: stable interfaces and types every other package codes against."""

from streamdeck_app.core.action import (
    Action,
    ActionExecutionError,
    action_from_dict,
    list_action_types,
    register_action,
)
from streamdeck_app.core.device import (
    DeviceAdapter,
    DeviceLayout,
    KeyEvent,
)
from streamdeck_app.core.models import Key, Page, Profile
from streamdeck_app.core.store import ProfileStore

__all__ = [
    "Action",
    "ActionExecutionError",
    "DeviceAdapter",
    "DeviceLayout",
    "Key",
    "KeyEvent",
    "Page",
    "Profile",
    "ProfileStore",
    "action_from_dict",
    "list_action_types",
    "register_action",
]
