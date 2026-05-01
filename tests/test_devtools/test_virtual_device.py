"""Tests for the software-only VirtualDevice."""

from __future__ import annotations

from typing import Any

import pytest
from PIL import Image
from PyQt6.QtCore import Qt

from scriptdeck.core.device import DeviceLayout, KeyEvent
from scriptdeck.devtools import VirtualDevice

pytest.importorskip("pytestqt")


def _make_image(size: int = 72) -> Image.Image:
    """Return a small solid-color PIL image for testing."""
    return Image.new("RGB", (size, size), (255, 0, 0))


class _EventCollector:
    def __init__(self) -> None:
        self.events: list[KeyEvent] = []

    def __call__(self, event: KeyEvent) -> None:
        self.events.append(event)


def test_layout_defaults() -> None:
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    deck = VirtualDevice()
    assert deck.layout.rows == 3
    assert deck.layout.cols == 5
    assert deck.layout.key_image_size == (72, 72)
    assert deck.layout.key_count == 15


def test_layout_can_be_overridden() -> None:
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    custom = DeviceLayout(rows=2, cols=3, key_image_size=(64, 64))
    deck = VirtualDevice(layout=custom)
    assert deck.layout == custom


def test_set_key_image_displays_pil(qtbot: Any) -> None:
    deck = VirtualDevice()
    qtbot.addWidget(deck)
    deck.connect()

    deck.set_key_image(0, _make_image())

    btn = deck._buttons[0]
    icon = btn.icon()
    assert not icon.isNull()
    pixmap = icon.pixmap(72, 72)
    assert pixmap is not None
    assert not pixmap.isNull()


def test_set_key_image_none_clears_icon(qtbot: Any) -> None:
    deck = VirtualDevice()
    qtbot.addWidget(deck)
    deck.connect()

    deck.set_key_image(0, _make_image())
    deck.set_key_image(0, None)

    assert deck._buttons[0].icon().isNull()


def test_button_press_and_release_fire_events(qtbot: Any) -> None:
    deck = VirtualDevice()
    qtbot.addWidget(deck)
    deck.connect()

    collector = _EventCollector()
    deck.on_key_event(collector)

    btn = deck._buttons[3]
    qtbot.mousePress(btn, Qt.MouseButton.LeftButton)
    qtbot.mouseRelease(btn, Qt.MouseButton.LeftButton)

    assert len(collector.events) == 2
    assert collector.events[0] == KeyEvent(key_index=3, pressed=True)
    assert collector.events[1] == KeyEvent(key_index=3, pressed=False)


def test_disconnect_hides_window(qtbot: Any) -> None:
    deck = VirtualDevice()
    qtbot.addWidget(deck)
    deck.connect()
    assert deck.is_connected

    deck.disconnect()
    assert not deck.is_connected


def test_set_brightness_changes_opacity(qtbot: Any) -> None:
    deck = VirtualDevice()
    qtbot.addWidget(deck)
    deck.connect()

    deck.set_brightness(50)
    assert deck.windowOpacity() == pytest.approx(0.5, abs=0.01)

    deck.set_brightness(100)
    assert deck.windowOpacity() == pytest.approx(1.0, abs=0.01)

    deck.set_brightness(0)
    assert deck.windowOpacity() == pytest.approx(0.0, abs=0.01)
