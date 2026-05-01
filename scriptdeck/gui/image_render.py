"""Render key images using Pillow.

Returns a ``PIL.Image.Image`` sized to ``layout.key_image_size`` in RGB mode.
Adapters re-encode (PNG, JPEG, raw RGB, RGB565, …) as their wire format requires.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scriptdeck.core.device import DeviceLayout

logger = logging.getLogger(__name__)


def render_key_image(
    layout: DeviceLayout,
    label: str,
    image_path: Path | None,
) -> Image.Image:
    """Return an RGB ``Image`` for a single key.

    If *image_path* points to an existing image it is composited behind the
    label. The label is drawn at the bottom of the image in a small font
    over a translucent dark bar for legibility.
    """
    size = layout.key_image_size
    img = Image.new("RGB", size, color=(30, 30, 30))
    draw = ImageDraw.Draw(img)

    if image_path is not None:
        try:
            bg = Image.open(image_path).convert("RGB")
            bg = bg.resize(size, Image.Resampling.LANCZOS)
            img.paste(bg, (0, 0))
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to load key image %s: %s", image_path, exc)

    if label:
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
        except Exception:  # noqa: BLE001
            font = ImageFont.load_default()

        bbox = draw.textbbox((0, 0), label, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        x = (size[0] - text_w) // 2
        y = size[1] - text_h - 4

        bar_margin = 2
        draw.rectangle(
            [
                x - bar_margin,
                y - bar_margin,
                x + text_w + bar_margin,
                y + text_h + bar_margin,
            ],
            fill=(0, 0, 0, 180),
        )
        draw.text((x, y), label, fill=(255, 255, 255), font=font)

    return img


def image_to_png_bytes(img: Image.Image) -> bytes:
    """Convenience: encode a PIL image to PNG bytes (used by the GUI preview)."""
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
