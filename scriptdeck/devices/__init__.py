"""Concrete DeviceAdapter implementations."""

from __future__ import annotations

from scriptdeck.devices.discovery import discover_devices
from scriptdeck.devices.elgato import ElgatoStreamDeckAdapter
from scriptdeck.devices.memory import MemoryDevice

__all__ = [
    "discover_devices",
    "ElgatoStreamDeckAdapter",
    "MemoryDevice",
]
