"""Tests for ElgatoStreamDeckAdapter.

All tests mock the underlying ``streamdeck`` library; no real hardware is
required.
"""

from __future__ import annotations

from typing import Any

from pytest_mock import MockerFixture

from streamdeck_app.core.device import DeviceLayout, KeyEvent
from streamdeck_app.devices.discovery import discover_devices
from streamdeck_app.devices.elgato import ElgatoStreamDeckAdapter


def _make_mock_deck(mocker: MockerFixture) -> Any:
    """Build a mock deck with sensible defaults."""
    deck = mocker.Mock()
    deck.deck_type.return_value = "Elgato Stream Deck Mini"
    deck.get_serial_number.return_value = "SN12345"
    deck.key_layout.return_value = (2, 3)
    deck.key_image_format.return_value = {"size": (80, 80)}
    deck.is_open.return_value = False
    deck.__enter__ = mocker.Mock(return_value=deck)
    deck.__exit__ = mocker.Mock(return_value=False)
    return deck


class TestElgatoStreamDeckAdapter:
    def test_name(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        assert adapter.name == "Elgato Stream Deck Mini"

    def test_serial(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        assert adapter.serial == "SN12345"

    def test_serial_fallback_on_error(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        deck.get_serial_number.side_effect = RuntimeError("boom")
        adapter = ElgatoStreamDeckAdapter(deck)
        assert adapter.serial == ""

    def test_layout(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        assert adapter.layout == DeviceLayout(
            rows=2, cols=3, key_image_size=(80, 80)
        )

    def test_is_connected_initially_false(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        assert not adapter.is_connected

    def test_connect_lifecycle(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        assert adapter.is_connected
        deck.open.assert_called_once()
        deck.reset.assert_called_once()
        deck.set_brightness.assert_called_once_with(30)
        deck.set_key_callback.assert_called_once()

    def test_connect_idempotent(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.connect()
        deck.open.assert_called_once()

    def test_disconnect_lifecycle(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.disconnect()
        assert not adapter.is_connected
        deck.reset.assert_called()
        deck.close.assert_called()

    def test_disconnect_idempotent(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.disconnect()
        deck.close.assert_not_called()

    def test_disconnect_closes_even_if_reset_raises(
        self, mocker: MockerFixture
    ) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        deck.reset.side_effect = RuntimeError("reset failed")
        adapter.disconnect()
        deck.close.assert_called()
        assert not adapter.is_connected

    def test_set_key_image_forwards_png(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        mocker.patch(
            "streamdeck_app.devices.elgato._PILHelper.to_native_key_format",
            return_value=b"native",
        )
        mock_image = mocker.Mock()
        mocker.patch("PIL.Image.open", return_value=mock_image)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.set_key_image(3, b"pngdata")
        deck.set_key_image.assert_called_once_with(3, b"native")

    def test_set_key_image_sends_none_for_clear(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.set_key_image(3, None)
        deck.set_key_image.assert_called_once_with(3, None)

    def test_set_brightness_forwards_clamped_value(
        self, mocker: MockerFixture
    ) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.set_brightness(75)
        deck.set_brightness.assert_called_with(75)

    def test_set_brightness_clamps_high(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.set_brightness(150)
        deck.set_brightness.assert_called_with(100)

    def test_set_brightness_clamps_low(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        adapter.connect()
        adapter.set_brightness(-10)
        deck.set_brightness.assert_called_with(0)

    def test_key_callback_translation(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        events: list[KeyEvent] = []
        adapter.on_key_event(events.append)
        adapter.connect()
        # Capture the callback registered with the deck
        callback = deck.set_key_callback.call_args[0][0]
        callback(deck, 5, True)
        callback(deck, 5, False)
        assert events == [
            KeyEvent(key_index=5, pressed=True),
            KeyEvent(key_index=5, pressed=False),
        ]

    def test_on_key_event_replaces_callback(self, mocker: MockerFixture) -> None:
        deck = _make_mock_deck(mocker)
        adapter = ElgatoStreamDeckAdapter(deck)
        first: list[KeyEvent] = []
        second: list[KeyEvent] = []
        adapter.on_key_event(first.append)
        adapter.on_key_event(second.append)
        adapter.connect()
        callback = deck.set_key_callback.call_args[0][0]
        callback(deck, 0, True)
        assert not first
        assert second == [KeyEvent(key_index=0, pressed=True)]


class TestDiscoverDevices:
    def test_returns_empty_list_when_library_missing(
        self, mocker: MockerFixture
    ) -> None:
        mocker.patch(
            "streamdeck_app.devices.discovery._STREAMDECK_AVAILABLE", False
        )
        assert discover_devices() == []

    def test_returns_wrapped_adapters(self, mocker: MockerFixture) -> None:
        mock_deck = _make_mock_deck(mocker)
        mock_manager = mocker.Mock()
        mock_manager.enumerate.return_value = [mock_deck]
        mocker.patch(
            "streamdeck_app.devices.discovery._dm_module.DeviceManager",
            return_value=mock_manager,
        )
        adapters = discover_devices()
        assert len(adapters) == 1
        assert isinstance(adapters[0], ElgatoStreamDeckAdapter)
        assert adapters[0].name == "Elgato Stream Deck Mini"

    def test_returns_empty_list_on_enumerate_error(
        self, mocker: MockerFixture
    ) -> None:
        mocker.patch(
            "streamdeck_app.devices.discovery._dm_module.DeviceManager",
            side_effect=RuntimeError("hidapi missing"),
        )
        assert discover_devices() == []
