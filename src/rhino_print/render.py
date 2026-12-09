"""Text -> 1-bit image. Image x = along the tape, image y = across the tape."""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from .geometry import Tape


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for name in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def render_text(text: str, tape: Tape, pad: int = 8) -> Image.Image:
    """Return a mode-'1' image, height == tape.printable, black (0) = print."""
    h = tape.printable
    size = max(8, h - 6)
    font = _font(size)
    while size > 8:
        l, t, r, b = font.getbbox(text)
        if b - t <= h:
            break
        size -= 1
        font = _font(size)
    l, t, r, b = font.getbbox(text)
    img = Image.new("1", (r - l + 2 * pad, h), 1)
    ImageDraw.Draw(img).text((pad - l, (h - (b - t)) // 2 - t), text, font=font, fill=0)
    return img
