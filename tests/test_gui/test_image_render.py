"""Tests for image_render module."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from scriptdeck.core.device import DeviceLayout
from scriptdeck.gui.image_render import image_to_png_bytes, render_key_image


@pytest.mark.parametrize("size", [(72, 72), (128, 128)])
def test_render_key_image_returns_pil_of_correct_size(size: tuple[int, int]) -> None:
    layout = DeviceLayout(rows=3, cols=5, key_image_size=size)
    img = render_key_image(layout, label="Hi", image_path=None)
    assert isinstance(img, Image.Image)
    assert img.size == size
    assert img.mode == "RGB"


def test_render_key_image_with_label() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    img = render_key_image(layout, label="Test", image_path=None)
    assert isinstance(img, Image.Image)


def test_render_key_image_missing_image_path_is_fine() -> None:
    layout = DeviceLayout(rows=2, cols=3, key_image_size=(72, 72))
    img = render_key_image(layout, label="", image_path=Path("/nope"))
    assert isinstance(img, Image.Image)


def test_image_to_png_bytes_roundtrip() -> None:
    layout = DeviceLayout(rows=1, cols=1, key_image_size=(16, 16))
    img = render_key_image(layout, label="X", image_path=None)
    png = image_to_png_bytes(img)
    assert png.startswith(b"\x89PNG")
