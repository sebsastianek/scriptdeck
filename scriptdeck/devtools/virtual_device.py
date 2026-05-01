"""On-screen software device for hardware-free development and demos."""

from __future__ import annotations

import io
import uuid
from abc import ABCMeta
from typing import TYPE_CHECKING

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QGridLayout, QPushButton, QWidget
from PyQt6.sip import wrappertype

from scriptdeck.core.device import DeviceAdapter, DeviceLayout, KeyEvent, KeyEventCallback

if TYPE_CHECKING:
    from PIL.Image import Image as PILImage
    from PyQt6.QtWidgets import QWidget


class _CombinedMeta(wrappertype, ABCMeta):  # type: ignore[misc]
    """Metaclass that merges Qt's sip wrappertype with Python's ABCMeta."""


# Default layout for the on-screen virtual device: 3 rows × 5 columns.
# Override by passing a custom DeviceLayout to ``VirtualDevice(layout=...)``.
DEFAULT_LAYOUT = DeviceLayout(rows=3, cols=5, key_image_size=(72, 72))


class _KeyButton(QPushButton):
    """A single key in the virtual device with press/release tracking."""

    def __init__(self, key_index: int, size_px: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._key_index = key_index
        self.setFixedSize(size_px, size_px)
        self.setCheckable(False)

    def mousePressEvent(self, event: object) -> None:  # noqa: N802
        deck = self._find_deck()
        if deck is not None:
            deck._on_button_pressed(self._key_index)  # noqa: SLF001
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: object) -> None:  # noqa: N802
        deck = self._find_deck()
        if deck is not None:
            deck._on_button_released(self._key_index)  # noqa: SLF001
        super().mouseReleaseEvent(event)

    def _find_deck(self) -> VirtualDevice | None:
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, VirtualDevice):
            parent = parent.parentWidget()
        return parent if isinstance(parent, VirtualDevice) else None


class VirtualDevice(QWidget, DeviceAdapter, metaclass=_CombinedMeta):
    """A PyQt6 widget that implements :class:`DeviceAdapter`.

    A software-only "on-screen device" for developing and demonstrating
    scriptdeck without any physical hardware. It is purely a dev affordance —
    not coupled to any specific vendor.

    .. note::
        Instantiating this class requires an existing QApplication in the
        current process. Tests that create a ``QApplication`` first (e.g. via
        ``pytest-qt``) are safe; otherwise create one with
        ``QApplication([])`` before constructing a ``VirtualDevice``.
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
        return "Virtual Device"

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

    def set_key_image(self, key_index: int, image: PILImage | None) -> None:
        """Render ``image`` (a PIL ``Image``) onto the key at ``key_index``, or clear it."""
        if not (0 <= key_index < len(self._buttons)):
            return
        button = self._buttons[key_index]
        if image is None:
            button.setIcon(QIcon())
            return
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        pixmap = QPixmap()
        pixmap.loadFromData(buf.getvalue())
        if not pixmap.isNull():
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
