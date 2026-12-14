#!/usr/bin/env python3
"""Draw the calibration label for one tape size, as an image for `rhino-print --image`.

Left to right: start bar, edge steps, a QR code the full height of the printable
band, a table-flip emoticon (turned across the tape), end bar. See README.md for how to read it.
"""
from __future__ import annotations

import argparse

from PIL import Image, ImageDraw, ImageFont

from rhino_print.geometry import TAPES, Tape, get_tape

# https://youtu.be/dQw4w9WgXcQ  (version 2, level L; made with `qrencode -t ASCII`)
QR = """
#######.#....####.#######
#.....#.#..###..#.#.....#
#.###.#.##..#.....#.###.#
#.###.#.###...#.#.#.###.#
#.###.#..##.##.#..#.###.#
#.....#.###..##.#.#.....#
#######.#.#.#.#.#.#######
..........##..##.........
##..###...#........#.####
.####...#....#.##...##.#.
.#....###########.##.##..
..#.##...#....#.#.#.#.##.
.#.#.####...#.#..##..####
##..#..#####.#.###..#..#.
.....##..#.#..###..####..
..##.#..####.......##.##.
##.##.##.#.#...########..
........###..#..#...#....
#######...#####.#.#.#....
#.....#.##..#.###...####.
#.###.#.##..#.#.########.
#.###.#....#...#.###..###
#.###.#..####...#.#..#.#.
#.....#.##..#.#....#####.
#######.#.#..#.#..#...###
""".split()

FLIP = "(╯°□°)╯ ︵ ┻━┻"
FONTS = ("DejaVuSans-Bold.ttf", "NotoSansCJK-Bold.ttc")   # the second has U+FE35
MIN_FONT = 10                 # smaller than this is unreadable; leave the text off

BAR = 4                       # width of the start and end bars
GAP = 24                      # blank lines between sections
STEPS = (0, 2, 4, 6, 8)       # rows in from each edge
STEP_W, STEP_GAP, STEP_LEN = 6, 8, 8
DIGITS = 14                   # font size of the number under each step
RAIL = 2                      # thickness of the edge lines


def bitmap(rows: list[str]) -> Image.Image:
    """Rows of '#' and '.' -> mode 'L' image, one pixel per character."""
    img = Image.new("L", (len(rows[0]), len(rows)), 255)
    img.putdata([0 if c == "#" else 255 for row in rows for c in row])
    return img


def glyph_font(char: str, size: int) -> ImageFont.FreeTypeFont:
    """The first of FONTS that has a glyph for char."""
    for name in FONTS:
        font = ImageFont.truetype(name, size)
        missing = font.getmask("\U0010ffff")
        mask = font.getmask(char)
        if char == " " or (mask.size, bytes(mask)) != (missing.size, bytes(missing)):
            return font
    raise OSError(f"no font in {FONTS} has U+{ord(char):04X}")


def flip_text(width: int) -> Image.Image | None:
    """FLIP at the largest font size no wider than width dots, or None if too small."""
    for size in range(width, MIN_FONT - 1, -1):
        fonts = [glyph_font(c, size) for c in FLIP]
        length = round(sum(f.getlength(c) for c, f in zip(FLIP, fonts)))
        if length <= width:
            break
    else:
        return None
    boxes = [f.getbbox(c, anchor="ls") for c, f in zip(FLIP, fonts)]
    top, bottom = min(b[1] for b in boxes), max(b[3] for b in boxes)
    img = Image.new("1", (length, bottom - top), 1)
    draw = ImageDraw.Draw(img)
    x = 0.0
    for char, font in zip(FLIP, fonts):
        draw.text((x, -top), char, font=font, fill=0, anchor="ls")
        x += font.getlength(char)
    return img.convert("L")


def make_label(tape: Tape) -> Image.Image:
    """Return a mode-'1' image of height tape.printable."""
    h = tape.printable
    qr = bitmap(QR).resize((h, h), Image.Resampling.NEAREST)
    flip = flip_text(h)
    if flip:
        flip = flip.rotate(270, expand=True)    # across the tape, to save length
    steps_w = len(STEPS) * (STEP_W + STEP_GAP) - STEP_GAP
    width = BAR + GAP + steps_w + GAP + h + GAP + (flip.width + GAP if flip else 0) + BAR

    img = Image.new("L", (width, h), 255)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"       # no antialiasing: the printer is 1-bit

    def block(x: int, y: int, w: int, height: int) -> None:
        draw.rectangle((x, y, x + w - 1, y + height - 1), fill=0)

    block(0, 0, BAR, h)
    x = BAR + GAP
    for inset in STEPS:
        block(x, inset, STEP_W, STEP_LEN)
        block(x, h - inset - STEP_LEN, STEP_W, STEP_LEN)
        if h - 2 * (max(STEPS) + STEP_LEN) >= DIGITS:     # room between the blocks
            number = str(inset)
            draw.text((x + STEP_W // 2, h // 2), number, font=glyph_font(number[0], DIGITS), fill=0, anchor="mm")
        x += STEP_W + STEP_GAP
    x += GAP - STEP_GAP
    img.paste(qr, (x, 0))
    x += h + GAP
    rail_x = x - GAP // 2     # leave the QR code some white before the lines start
    block(rail_x, 0, width - rail_x, RAIL)
    block(rail_x, h - RAIL, width - rail_x, RAIL)
    if flip:
        img.paste(flip, (x, (h - flip.height) // 2))
    block(width - BAR, 0, BAR, h)
    return img.convert("1", dither=Image.Dither.NONE)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--tape", type=int, default=18, choices=sorted(TAPES), help="tape width in mm")
    p.add_argument("-o", "--out", default="calibration.png", help="image to write (default %(default)s)")
    a = p.parse_args(argv)
    img = make_label(get_tape(a.tape))
    img.save(a.out)
    print(f"{a.out}: {img.width} x {img.height} dots")
    if img.height < 75:
        print("warning: under 3 dots per QR module at this size; the code may not scan")
    print(f"print with: rhino-print --tape {a.tape} --image {a.out}")


if __name__ == "__main__":
    main()
