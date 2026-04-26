"""Device abstraction.

Anything that can light up keys and report key presses implements `DeviceAdapter`.
The GUI only ever talks to this interface — it does not know whether it is driving
real hardware, a software stand-in, or a future device class.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceLayout:
    """Physical key arrangement of a device."""

    rows: int
    cols: int
    key_image_size: tuple[int, int]  # (width_px, height_px) for set_key_image bytes

    @property
    def key_count(self) -> int:
        return self.rows * self.cols


@dataclass(frozen=True)
class KeyEvent:
    """A press or release of a single key."""

    key_index: int
    pressed: bool  # True=down, False=up


KeyEventCallback = Callable[[KeyEvent], None]


class DeviceAdapter(ABC):
    """Pluggable device interface.

    Lifecycle: construct → `connect()` → drive (`set_key_image`, etc.) → `disconnect()`.

    Implementations may invoke `KeyEventCallback` from a background thread; consumers
    that touch GUI state must marshal back to the UI thread themselves.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable device name (e.g. 'Elgato Stream Deck MK.2')."""

    @property
    @abstractmethod
    def serial(self) -> str:
        """Stable per-device id. Empty string if not available."""

    @property
    @abstractmethod
    def layout(self) -> DeviceLayout: ...

    @property
    @abstractmethod
    def is_connected(self) -> bool: ...

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def set_key_image(self, key_index: int, png_bytes: bytes | None) -> None:
        """Render `png_bytes` onto key `key_index`. None clears the key."""

    @abstractmethod
    def set_brightness(self, percent: int) -> None:
        """0..100. Implementations may clamp."""

    @abstractmethod
    def on_key_event(self, callback: KeyEventCallback) -> None:
        """Register a key-event callback. Replaces any previous callback."""
