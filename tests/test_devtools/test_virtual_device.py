"""Tests for the software-only VirtualStreamDeck."""

from __future__ import annotations

import io
from typing import Any

import pytest

from PyQt6.QtCore import Qt

from streamdeck_app.core.device import DeviceLayout, KeyEvent
from streamdeck_app.devtools import VirtualStreamDeck

pytest.importorskip("pytestqt")


def _make_png_bytes(size: int = 72) -> bytes:
    """Return a minimal valid PNG byte stream for testing."""
    from PIL import Image

    img = Image.new("RGBA", (size, size), (255, 0, 0, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _EventCollector:
    def __init__(self) -> None:
        self.events: list[KeyEvent] = []

    def __call__(self, event: KeyEvent) -> None:
        self.events.append(event)


def test_layout_defaults_to_standard_stream_deck() -> None:
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    deck = VirtualStreamDeck()
    assert deck.layout.rows == 3
    assert deck.layout.cols == 5
    assert deck.layout.key_image_size == (72, 72)
    assert deck.layout.key_count == 15


def test_layout_can_be_overridden() -> None:
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    custom = DeviceLayout(rows=2, cols=3, key_image_size=(64, 64))
    deck = VirtualStreamDeck(layout=custom)
    assert deck.layout == custom


def test_set_key_image_displays_bytes(qtbot: Any) -> None:
    deck = VirtualStreamDeck()
    qtbot.addWidget(deck)
    deck.connect()

    png = _make_png_bytes()
    deck.set_key_image(0, png)

    btn = deck._buttons[0]
    icon = btn.icon()
    assert not icon.isNull()
    pixmap = icon.pixmap(72, 72)
    assert pixmap is not None
    assert not pixmap.isNull()


def test_set_key_image_none_clears_icon(qtbot: Any) -> None:
    deck = VirtualStreamDeck()
    qtbot.addWidget(deck)
    deck.connect()

    deck.set_key_image(0, _make_png_bytes())
    deck.set_key_image(0, None)

    assert deck._buttons[0].icon().isNull()


def test_button_press_and_release_fire_events(qtbot: Any) -> None:
    deck = VirtualStreamDeck()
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
    deck = VirtualStreamDeck()
    qtbot.addWidget(deck)
    deck.connect()
    assert deck.is_connected

    deck.disconnect()
    assert not deck.is_connected


def test_set_brightness_changes_opacity(qtbot: Any) -> None:
    deck = VirtualStreamDeck()
    qtbot.addWidget(deck)
    deck.connect()

    deck.set_brightness(50)
    assert deck.windowOpacity() == pytest.approx(0.5, abs=0.01)

    deck.set_brightness(100)
    assert deck.windowOpacity() == pytest.approx(1.0, abs=0.01)

    deck.set_brightness(0)
    assert deck.windowOpacity() == pytest.approx(0.0, abs=0.01)
