"""Tests for MemoryDevice."""

from __future__ import annotations

from PIL import Image

from scriptdeck.core.device import DeviceLayout, KeyEvent
from scriptdeck.devices.memory import MemoryDevice


def _img(color: tuple[int, int, int] = (10, 20, 30)) -> Image.Image:
    return Image.new("RGB", (8, 8), color=color)


class TestMemoryDevice:
    def test_default_layout(self) -> None:
        dev = MemoryDevice()
        assert dev.layout == DeviceLayout(rows=3, cols=5, key_image_size=(72, 72))

    def test_custom_layout(self) -> None:
        layout = DeviceLayout(rows=2, cols=3, key_image_size=(64, 64))
        dev = MemoryDevice(layout=layout)
        assert dev.layout == layout

    def test_name(self) -> None:
        dev = MemoryDevice()
        assert dev.name == "Memory Device"

    def test_serial_is_empty(self) -> None:
        dev = MemoryDevice()
        assert dev.serial == ""

    def test_connect_sets_connected(self) -> None:
        dev = MemoryDevice()
        assert not dev.is_connected
        dev.connect()
        assert dev.is_connected

    def test_disconnect_clears_connected(self) -> None:
        dev = MemoryDevice()
        dev.connect()
        dev.disconnect()
        assert not dev.is_connected

    def test_disconnect_clears_images_and_callback(self) -> None:
        dev = MemoryDevice()
        dev.connect()
        dev.set_key_image(0, _img())
        dev.on_key_event(lambda e: None)
        dev.disconnect()
        assert 0 not in dev._images
        assert dev._callback is None

    def test_set_key_image_storage(self) -> None:
        dev = MemoryDevice()
        dev.connect()
        img0 = _img(color=(1, 2, 3))
        dev.set_key_image(0, img0)
        dev.set_key_image(1, None)
        assert dev._images[0] is img0
        assert dev._images[1] is None

    def test_supports_brightness_default_true(self) -> None:
        assert MemoryDevice().supports_brightness is True

    def test_simulate_connection_change_fires_callback(self) -> None:
        dev = MemoryDevice()
        seen: list[bool] = []
        dev.on_connection_change(seen.append)
        dev.simulate_connection_change(False)
        dev.simulate_connection_change(True)
        assert seen == [False, True]
        assert dev.is_connected is True

    def test_no_connection_callback_is_safe(self) -> None:
        # Default no-op when no callback was registered.
        dev = MemoryDevice()
        dev.simulate_connection_change(False)  # must not raise

    def test_press_fires_callback(self) -> None:
        dev = MemoryDevice()
        events: list[KeyEvent] = []
        dev.on_key_event(events.append)
        dev.press(4)
        assert events == [KeyEvent(key_index=4, pressed=True)]

    def test_release_fires_callback(self) -> None:
        dev = MemoryDevice()
        events: list[KeyEvent] = []
        dev.on_key_event(events.append)
        dev.release(2)
        assert events == [KeyEvent(key_index=2, pressed=False)]

    def test_press_release_without_callback_does_not_raise(self) -> None:
        dev = MemoryDevice()
        dev.press(0)
        dev.release(0)

    def test_brightness_clamped_low(self) -> None:
        dev = MemoryDevice()
        dev.set_brightness(-10)
        assert dev._brightness == 0

    def test_brightness_clamped_high(self) -> None:
        dev = MemoryDevice()
        dev.set_brightness(150)
        assert dev._brightness == 100  # noqa: PLR2004

    def test_brightness_unmodified_in_range(self) -> None:
        dev = MemoryDevice()
        dev.set_brightness(42)
        assert dev._brightness == 42  # noqa: PLR2004

    def test_callback_replaced(self) -> None:
        dev = MemoryDevice()
        first_calls: list[KeyEvent] = []
        second_calls: list[KeyEvent] = []
        dev.on_key_event(first_calls.append)
        dev.on_key_event(second_calls.append)
        dev.press(0)
        assert not first_calls
        assert second_calls == [KeyEvent(key_index=0, pressed=True)]
