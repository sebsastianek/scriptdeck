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
    DEVICE_API_VERSION,
    ConnectionChangeCallback,
    DeviceAdapter,
    DeviceLayout,
    KeyEvent,
    KeyEventCallback,
)
from scriptdeck.core.models import Key, Page, Profile
from scriptdeck.core.store import ProfileStore

__all__ = [
    "DEVICE_API_VERSION",
    "Action",
    "ActionContext",
    "ActionExecutionError",
    "ConnectionChangeCallback",
    "DeviceAdapter",
    "DeviceLayout",
    "Key",
    "KeyEvent",
    "KeyEventCallback",
    "Page",
    "Profile",
    "ProfileStore",
    "action_from_dict",
    "list_action_types",
    "register_action",
]
