"""Tests for image_render module."""

from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image

from streamdeck_app.core.device import DeviceLayout
from streamdeck_app.gui.image_render import render_key_image


@pytest.mark.parametrize("size", [(72, 72), (128, 128)])
def test_render_key_image_returns_png_of_correct_size(size: tuple[int, int]) -> None:
    layout = DeviceLayout(rows=3, cols=5, key_image_size=size)
    png = render_key_image(layout, label="Hi", image_path=None)
    assert png.startswith(b"\x89PNG")
    img = Image.open(BytesIO(png))
    assert img.size == size
    assert img.format == "PNG"


def test_render_key_image_with_label() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    png = render_key_image(layout, label="Test", image_path=None)
    assert isinstance(png, bytes)
    assert len(png) > 0


def test_render_key_image_missing_image_path_is_fine() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    png = render_key_image(layout, label="", image_path=__import__("pathlib").Path("/nope"))
    assert png.startswith(b"\x89PNG")
