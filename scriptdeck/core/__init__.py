"""Core domain: stable interfaces and types every other package codes against."""

from scriptdeck.core.action import (
    Action,
    ActionContext,
    ActionExecutionError,
    action_from_dict,
    list_action_types,
    register_action,
)
from scriptdeck.core.device import (
    DeviceAdapter,
    DeviceLayout,
    KeyEvent,
)
from scriptdeck.core.models import Key, Page, Profile
from scriptdeck.core.store import ProfileStore

__all__ = [
    "Action",
    "ActionContext",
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
