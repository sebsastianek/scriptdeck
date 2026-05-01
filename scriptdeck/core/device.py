"""Device abstraction.

Anything that can light up keys and report key presses implements `DeviceAdapter`.
The GUI only ever talks to this interface — it does not know whether it is driving
real hardware, a software stand-in, or a future device class.

Threading rules
---------------
- ``connect``, ``disconnect``, ``set_key_image``, ``set_brightness`` are called
  from the GUI thread. Don't block them.
- ``on_key_event`` callbacks may be invoked from a background thread; the
  controller marshals to the UI thread internally — adapters do not need to.
- ``on_connection_change`` callbacks may also fire from a background thread.

Plugin contract version
-----------------------
``DEVICE_API_VERSION`` is exported from ``scriptdeck.core``. External plugins
should assert ``DEVICE_API_VERSION >= N`` if they rely on a feature added in
that version. Bumps are minor (additive) unless explicitly noted.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL.Image import Image as PILImage


DEVICE_API_VERSION = 1
"""Bumped when the adapter contract changes. Plugins should assert against this."""


@dataclass(frozen=True)
class DeviceLayout:
    """Physical key arrangement of a device."""

    rows: int
    cols: int
    key_image_size: tuple[int, int]
    """``(width_px, height_px)`` — the size scriptdeck renders key images at.
    Adapters re-encode (PNG → JPEG, RGB565, etc.) as their wire format requires.
    """

    @property
    def key_count(self) -> int:
        return self.rows * self.cols


@dataclass(frozen=True)
class KeyEvent:
    """A press or release of a single key."""

    key_index: int
    pressed: bool  # True=down, False=up


KeyEventCallback = Callable[[KeyEvent], None]
ConnectionChangeCallback = Callable[[bool], None]
"""Fired with ``True`` when the device becomes available, ``False`` when it goes away."""


class DeviceAdapter(ABC):
    """Pluggable device interface.

    Lifecycle: construct → ``connect()`` → drive (``set_key_image`` etc.) → ``disconnect()``.

    Eight required members (``name``, ``serial``, ``layout``, ``is_connected``,
    ``connect``, ``disconnect``, ``set_key_image``, ``on_key_event``) plus three
    optional hooks (``set_brightness`` + ``supports_brightness``,
    ``on_connection_change``) that adapters override only if their hardware
    supports them.
    """

    # ------------------------------------------------------------------
    # Capability flags (override in subclasses to advertise what the
    # device supports; the GUI hides UI for capabilities set to False).
    # ------------------------------------------------------------------

    supports_brightness: bool = True
    """Set to ``False`` if the device has no brightness control. The GUI will
    hide its brightness slider when the active device reports ``False``."""

    # ------------------------------------------------------------------
    # Required: identity & layout
    # ------------------------------------------------------------------

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable device name (e.g. 'Acme HID Grid 4x4')."""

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

    # ------------------------------------------------------------------
    # Required: lifecycle
    # ------------------------------------------------------------------

    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    # ------------------------------------------------------------------
    # Required: output
    # ------------------------------------------------------------------

    @abstractmethod
    def set_key_image(self, key_index: int, image: PILImage | None) -> None:
        """Render ``image`` onto key ``key_index``. ``None`` clears the key.

        ``image`` is a Pillow ``Image`` already sized to ``layout.key_image_size``
        in mode ``"RGB"``. The adapter is responsible for any encoding/transform
        the device wire protocol needs (PNG, JPEG, raw RGB, RGB565, rotation,
        mirroring, etc.). Pillow gives you one-liners for all common targets::

            buf = io.BytesIO()
            image.save(buf, "JPEG", quality=90)
            wire_bytes = buf.getvalue()

        scriptdeck does not retain a reference to ``image`` after this call.
        """

    # ------------------------------------------------------------------
    # Optional: brightness (default no-op for devices without the feature)
    # ------------------------------------------------------------------

    def set_brightness(self, percent: int) -> None:  # noqa: B027 (intentional default no-op)
        """Set device brightness to ``percent`` (0..100; implementations may clamp).

        Default implementation is a no-op. Adapters whose hardware supports
        brightness should override this **and** leave ``supports_brightness``
        at its default ``True``. Adapters with no brightness control should
        leave the no-op default and set ``supports_brightness = False`` so
        the GUI hides its slider.
        """

    # ------------------------------------------------------------------
    # Required: input
    # ------------------------------------------------------------------

    @abstractmethod
    def on_key_event(self, callback: KeyEventCallback) -> None:
        """Register a key-event callback. Replaces any previous callback.

        The callback may be invoked from any thread; scriptdeck's controller
        marshals back to the GUI thread itself.
        """

    # ------------------------------------------------------------------
    # Optional: connection state (default no-op)
    # ------------------------------------------------------------------

    def on_connection_change(  # noqa: B027 (intentional default no-op)
        self, callback: ConnectionChangeCallback
    ) -> None:
        """Register a callback fired when ``is_connected`` flips asynchronously.

        Use this to surface USB unplug / replug events. Default is a no-op:
        adapters that cannot detect runtime connection changes simply never
        invoke a callback. May be called from any thread.
        """
