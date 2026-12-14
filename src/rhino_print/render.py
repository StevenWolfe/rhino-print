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


def render_rotated(text: str, tape: Tape, direction: int = 90) -> Image.Image:
    """Text turned 90 deg so it runs ACROSS the tape (fits the printable band).

    direction 90 = counter-clockwise (reads bottom-to-top), 270 = clockwise.
    Returns a mode-'1' image of height tape.printable.
    """
    w = tape.printable
    size = w
    while size > 8:
        font = _font(size)
        l, t, r, b = font.getbbox(text)
        if r - l <= w:
            break
        size -= 1
    l, t, r, b = font.getbbox(text)
    img = Image.new("1", (w, b - t + 2 * 4), 1)
    ImageDraw.Draw(img).text(((w - (r - l)) // 2 - l, 4 - t), text, font=font, fill=0)
    return img.rotate(direction, expand=True)


def join_with_gap(images: list[Image.Image], gap_px: int) -> Image.Image:
    """Place images end to end along the tape, separated by gap_px blank lines."""
    h = images[0].height
    out = Image.new("1", (sum(i.width for i in images) + gap_px * (len(images) - 1), h), 1)
    x = 0
    for i in images:
        out.paste(i, (x, 0))
        x += i.width + gap_px
    return out


def render_rect(length: int, tape: Tape, line: int = 2) -> Image.Image:
    """Outline rectangle `length` dots along the tape, full printable band across."""
    from PIL import ImageDraw
    img = Image.new("1", (length, tape.printable), 1)
    ImageDraw.Draw(img).rectangle((0, 0, length - 1, tape.printable - 1), outline=0, width=line)
    return img


def load_image(path: str) -> Image.Image:
    """Read an image file as mode '1' by threshold (no dithering); transparency is white."""
    with Image.open(path) as src:
        rgba = src.convert("RGBA")
    flat = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
    return flat.convert("L").point(lambda v: 255 if v >= 128 else 0).convert("1", dither=Image.Dither.NONE)
