"""Image -> byte stream.

HYPOTHESIS (docs/PROTOCOL.md): LabelManager-family ESC/SYN raster protocol.
  ESC C n   tape colour        ESC D n   bytes per line
  SYN data  one raster line    ESC E     cut      ESC A  status request
Each raster line is one column of the image (across the tape), bit order within a byte: see LSB_FIRST.
"""
from __future__ import annotations

from PIL import Image

from .geometry import HEAD_BYTES, HEAD_DOTS, Tape

ESC = 0x1B
SYN = 0x16


LSB_FIRST = True  # T5: MSB-first scrambled glyphs in 8-dot bands; see docs/PROTOCOL.md
# Blank lines appended so the tail of a job feeds out (T5/T6). 108 is twice the measured
# head-to-cutter distance, so the blank tape matches at both ends (T11/T12).
TRAILER_LINES = 108


def pack_column(bits: list[int], offset: int, width: int = HEAD_DOTS,
                lsb_first: bool | None = None) -> bytes:
    """Pack dots (1 = print) into width/8 bytes, placed at `offset`.

    Within each byte the first dot is the LSB if lsb_first (default LSB_FIRST), else the MSB.
    """
    if lsb_first is None:
        lsb_first = LSB_FIRST
    if offset + len(bits) > width:
        raise ValueError("column does not fit in head width")
    padded = [0] * offset + list(bits) + [0] * (width - offset - len(bits))
    out = bytearray()
    for i in range(0, width, 8):
        v = 0
        for k, b in enumerate(padded[i:i + 8]):
            if b:
                v |= (1 << k) if lsb_first else (0x80 >> k)
        out.append(v)
    return bytes(out)


def image_columns(img: Image.Image, tape: Tape) -> list[bytes]:
    if img.height != tape.printable:
        raise ValueError(f"image height {img.height} != printable {tape.printable} for {tape.mm} mm")
    img = img.convert("1")
    px = img.load()
    return [
        pack_column([1 if px[x, y] == 0 else 0 for y in range(img.height)], tape.head_offset)
        for x in range(img.width)
    ]


def build_job(columns: list[bytes], tape_color: int = 0, cut: bool = False,
              bytes_per_line: int = HEAD_BYTES, trailer: int = TRAILER_LINES) -> bytes:
    out = bytearray([ESC, ord("C"), tape_color, ESC, ord("D"), bytes_per_line])
    for col in columns:
        if len(col) != bytes_per_line:
            raise ValueError("column length != bytes_per_line")
        out.append(SYN)
        out += col
    for _ in range(trailer):
        out.append(SYN)
        out += bytes(bytes_per_line)
    if cut:
        out += bytes([ESC, ord("E")])
    return bytes(out)


def feed_job(trailer: int = TRAILER_LINES) -> bytes:
    """Blank tape, to push out what an interrupted job left behind.

    The leading NULs finish a raster line that was cut off mid-way (HYPOTHESIS: not yet
    tried on an interrupted printer, nor that stray NULs are otherwise ignored).
    """
    return bytes(HEAD_BYTES) + build_job([], trailer=trailer)


def status_request() -> bytes:
    return bytes([ESC, ord("A")])


def solid_bar(tape: Tape, lines: int = 40) -> list[bytes]:
    col = pack_column([1] * tape.printable, tape.head_offset)
    return [col] * lines


def test_pattern(tape: Tape) -> list[bytes]:
    """Alternating 8-line bars, then a single-pixel diagonal."""
    cols = []
    for blk in range(4):
        cols += [pack_column([1] * tape.printable, tape.head_offset) if blk % 2 == 0
                 else pack_column([0] * tape.printable, tape.head_offset)] * 8
    for i in range(tape.printable):
        bits = [0] * tape.printable
        bits[i] = 1
        cols.append(pack_column(bits, tape.head_offset))
    return cols
