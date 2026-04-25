"""Concrete DeviceAdapter implementations."""

from __future__ import annotations

from streamdeck_app.devices.discovery import discover_devices
from streamdeck_app.devices.elgato import ElgatoStreamDeckAdapter
from streamdeck_app.devices.memory import MemoryDevice

__all__ = [
    "discover_devices",
    "ElgatoStreamDeckAdapter",
    "MemoryDevice",
]
