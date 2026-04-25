"""In-process mock device for tests."""

from __future__ import annotations

from streamdeck_app.core.device import DeviceAdapter, DeviceLayout, KeyEvent, KeyEventCallback


class MemoryDevice(DeviceAdapter):
    """In-process mock device that stores state in memory.

    No I/O, no threads.  Callbacks are fired synchronously from
    :meth:`press` and :meth:`release`.
    """

    def __init__(self, layout: DeviceLayout | None = None) -> None:
        self._layout = layout or DeviceLayout(
            rows=3, cols=5, key_image_size=(72, 72)
        )
        self._connected = False
        self._brightness = 100
        self._images: dict[int, bytes | None] = {}
        self._callback: KeyEventCallback | None = None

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

    def set_key_image(self, key_index: int, png_bytes: bytes | None) -> None:
        self._images[key_index] = png_bytes

    def set_brightness(self, percent: int) -> None:
        self._brightness = max(0, min(100, percent))

    def on_key_event(self, callback: KeyEventCallback) -> None:
        self._callback = callback

    @property
    def images(self) -> dict[int, bytes | None]:
        """Read-only view of stored key images, by index."""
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
