"""DeviceAdapter implementation for real Elgato Stream Deck hardware."""

from __future__ import annotations

import contextlib
import io
from typing import TYPE_CHECKING, cast

from streamdeck_app.core.device import DeviceAdapter, DeviceLayout, KeyEvent, KeyEventCallback

try:
    import StreamDeck.ImageHelpers.PILHelper as _PILHelper

    _STREAMDECK_AVAILABLE = True
except Exception:
    _STREAMDECK_AVAILABLE = False

if TYPE_CHECKING:
    from StreamDeck.Devices.StreamDeck import StreamDeck as _StreamDeck


class ElgatoStreamDeckAdapter(DeviceAdapter):
    """Wraps a ``streamdeck`` library device instance.

    Safe to import when the ``streamdeck`` package is missing; an error is
    raised only when methods that touch the library are called.
    """

    def __init__(self, deck: _StreamDeck) -> None:
        self._deck = deck
        self._callback: KeyEventCallback | None = None
        self._connected = False

    @property
    def name(self) -> str:
        return cast(str, self._deck.deck_type())

    @property
    def serial(self) -> str:
        try:
            return cast(str, self._deck.get_serial_number())
        except Exception:
            return ""

    @property
    def layout(self) -> DeviceLayout:
        rows, cols = self._deck.key_layout()
        fmt = self._deck.key_image_format()
        width, height = fmt["size"]
        return DeviceLayout(
            rows=rows,
            cols=cols,
            key_image_size=(width, height),
        )

    @property
    def is_connected(self) -> bool:
        return self._connected

    def connect(self) -> None:
        if self._connected:
            return
        self._deck.open()
        with self._deck:
            self._deck.reset()
            self._deck.set_brightness(30)
            self._deck.set_key_callback(self._on_key_change)
        self._connected = True

    def disconnect(self) -> None:
        if not self._connected:
            return
        self._connected = False
        try:
            with self._deck:
                self._deck.reset()
                self._deck.close()
        except Exception:
            with contextlib.suppress(Exception):
                self._deck.close()

    def set_key_image(self, key_index: int, png_bytes: bytes | None) -> None:
        if png_bytes is None:
            image_data: bytes | None = None
        else:
            if not _STREAMDECK_AVAILABLE:
                raise RuntimeError("streamdeck library is not available")
            from PIL import Image  # noqa: PLC0415

            image = Image.open(io.BytesIO(png_bytes))
            image_data = _PILHelper.to_native_key_format(self._deck, image)
        with self._deck:
            self._deck.set_key_image(key_index, image_data)

    def set_brightness(self, percent: int) -> None:
        clamped = max(0, min(100, percent))
        with self._deck:
            self._deck.set_brightness(clamped)

    def on_key_event(self, callback: KeyEventCallback) -> None:
        self._callback = callback

    def _on_key_change(self, deck: _StreamDeck, key: int, state: bool) -> None:
        """Translate ``streamdeck`` (deck, key, state) → ``KeyEvent``."""
        del deck  # unused
        if self._callback is not None:
            self._callback(KeyEvent(key_index=key, pressed=state))
