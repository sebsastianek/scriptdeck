"""Software-only Stream Deck for hardware-free development and demos."""

from __future__ import annotations

import uuid
from abc import ABCMeta
from typing import TYPE_CHECKING

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QGridLayout, QPushButton, QWidget
from PyQt6.sip import wrappertype

from streamdeck_app.core.device import DeviceAdapter, DeviceLayout, KeyEvent, KeyEventCallback

if TYPE_CHECKING:
    from PyQt6.QtWidgets import QWidget


class _CombinedMeta(wrappertype, ABCMeta):  # type: ignore[misc]
    """Metaclass that merges Qt's sip wrappertype with Python's ABCMeta."""


# Standard 15-key Stream Deck layout used by the original Elgato Stream Deck.
DEFAULT_LAYOUT = DeviceLayout(rows=3, cols=5, key_image_size=(72, 72))


class _KeyButton(QPushButton):
    """A single key in the virtual deck with press/release tracking."""

    def __init__(self, key_index: int, size_px: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._key_index = key_index
        self.setFixedSize(size_px, size_px)
        self.setCheckable(False)

    def mousePressEvent(self, event: object) -> None:  # noqa: N802
        if isinstance(event, object):
            deck = self._find_deck()
            if deck is not None:
                deck._on_button_pressed(self._key_index)  # noqa: SLF001
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: object) -> None:  # noqa: N802
        if isinstance(event, object):
            deck = self._find_deck()
            if deck is not None:
                deck._on_button_released(self._key_index)  # noqa: SLF001
        super().mouseReleaseEvent(event)

    def _find_deck(self) -> VirtualStreamDeck | None:
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, VirtualStreamDeck):
            parent = parent.parentWidget()
        return parent if isinstance(parent, VirtualStreamDeck) else None


class VirtualStreamDeck(QWidget, DeviceAdapter, metaclass=_CombinedMeta):
    """A PyQt6 widget that implements :class:`DeviceAdapter`.

    This allows the rest of the application to be developed and demonstrated
    without physical Stream Deck hardware.

    .. note::
        Instantiating this class requires an existing QApplication in the
        current process. Tests that create a ``QApplication`` first (e.g. via
        ``pytest-qt``) are safe; otherwise create one with
        ``QApplication([])`` before constructing a ``VirtualStreamDeck``.
    """

    def __init__(
        self,
        layout: DeviceLayout | None = None,
        parent: QWidget | None = None,
    ) -> None:
        QWidget.__init__(self, parent)
        self._layout = layout or DEFAULT_LAYOUT
        self._serial = uuid.uuid4().hex
        self._callback: KeyEventCallback | None = None
        self._buttons: list[_KeyButton] = []
        self._build_ui()

    # --- DeviceAdapter properties ---

    @property
    def name(self) -> str:
        return "Virtual Stream Deck"

    @property
    def serial(self) -> str:
        return self._serial

    @property
    def layout(self) -> DeviceLayout:
        return self._layout

    @property
    def is_connected(self) -> bool:
        return self.isVisible()

    # --- DeviceAdapter methods ---

    def connect(self) -> None:
        """Show the virtual device window."""
        self.show()
        self.raise_()
        self.activateWindow()

    def disconnect(self) -> None:
        """Hide the virtual device window."""
        self.hide()

    def set_key_image(self, key_index: int, png_bytes: bytes | None) -> None:
        """Render ``png_bytes`` onto the key at ``key_index``, or clear it."""
        if not (0 <= key_index < len(self._buttons)):
            return
        button = self._buttons[key_index]
        if png_bytes is None:
            button.setIcon(QIcon())
            return
        pixmap = QPixmap()
        pixmap.loadFromData(png_bytes)
        if not pixmap.isNull():
            # Scale to the button size while keeping aspect ratio
            size = self.layout.key_image_size
            scaled = pixmap.scaled(
                size[0],
                size[1],
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            button.setIcon(QIcon(scaled))
            button.setIconSize(QSize(size[0], size[1]))

    def set_brightness(self, percent: int) -> None:
        """Adjust the overall window opacity (0..100)."""
        clamped = max(0, min(100, percent))
        self.setWindowOpacity(clamped / 100.0)

    def on_key_event(self, callback: KeyEventCallback) -> None:
        """Register the key-event callback, replacing any previous one."""
        self._callback = callback

    # --- Internal helpers ---

    def _build_ui(self) -> None:
        self.setWindowTitle(self.name)
        grid = QGridLayout(self)
        grid.setSpacing(8)
        grid.setContentsMargins(12, 12, 12, 12)

        size_px = max(self._layout.key_image_size)
        for idx in range(self._layout.key_count):
            row = idx // self._layout.cols
            col = idx % self._layout.cols
            btn = _KeyButton(idx, size_px, parent=self)
            self._buttons.append(btn)
            grid.addWidget(btn, row, col)

    def _on_button_pressed(self, key_index: int) -> None:
        if self._callback is not None:
            self._callback(KeyEvent(key_index=key_index, pressed=True))

    def _on_button_released(self, key_index: int) -> None:
        if self._callback is not None:
            self._callback(KeyEvent(key_index=key_index, pressed=False))
