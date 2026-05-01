"""In-process mock device for tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

from scriptdeck.core.device import (
    ConnectionChangeCallback,
    DeviceAdapter,
    DeviceLayout,
    KeyEvent,
    KeyEventCallback,
)

if TYPE_CHECKING:
    from PIL.Image import Image as PILImage


class MemoryDevice(DeviceAdapter):
    """In-process mock device that stores state in memory.

    No I/O, no threads. Callbacks are fired synchronously from
    :meth:`press`, :meth:`release`, and :meth:`simulate_disconnect`.
    """

    def __init__(self, layout: DeviceLayout | None = None) -> None:
        self._layout = layout or DeviceLayout(
            rows=3, cols=5, key_image_size=(72, 72)
        )
        self._connected = False
        self._brightness = 100
        self._images: dict[int, PILImage | None] = {}
        self._callback: KeyEventCallback | None = None
        self._connection_callback: ConnectionChangeCallback | None = None

    @property
    def name(self) -> str:
        return "Memory Device"

    @property
    def serial(self) -> str:
        return ""

    @property
    def layout(self) -> DeviceLayout:
        return self._layout

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> None:
        self._connected = True

    def disconnect(self) -> None:
        self._connected = False
        self._images.clear()
        self._callback = None
        self._connection_callback = None

    def set_key_image(self, key_index: int, image: PILImage | None) -> None:
        self._images[key_index] = image

    def set_brightness(self, percent: int) -> None:
        self._brightness = max(0, min(100, percent))

    def on_key_event(self, callback: KeyEventCallback) -> None:
        self._callback = callback

    def on_connection_change(self, callback: ConnectionChangeCallback) -> None:
        self._connection_callback = callback

    @property
    def images(self) -> dict[int, PILImage | None]:
        """Read-only view of stored PIL images, by index."""
        return self._images

    def simulate_key_event(self, event: KeyEvent) -> None:
        """Fire `event` to the registered callback (no-op if none)."""
        if self._callback is not None:
            self._callback(event)

    def press(self, key_index: int) -> None:
        """Simulate a key press, firing the registered callback."""
        self.simulate_key_event(KeyEvent(key_index=key_index, pressed=True))

    def release(self, key_index: int) -> None:
        """Simulate a key release, firing the registered callback."""
        self.simulate_key_event(KeyEvent(key_index=key_index, pressed=False))

    def simulate_connection_change(self, connected: bool) -> None:
        """Fire a connection-change event for tests."""
        self._connected = connected
        if self._connection_callback is not None:
            self._connection_callback(connected)
