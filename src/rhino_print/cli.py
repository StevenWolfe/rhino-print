from __future__ import annotations

import argparse
import sys

from . import device, protocol
from .geometry import TAPES, get_tape
from .render import join_with_gap, load_image, render_rect, render_rotated, render_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rhino-print", description="Experimental DYMO Rhino 6000 printing")
    p.add_argument("text", nargs="*", help="text to print (several words = several blocks with --rotate)")
    p.add_argument("--rotate", type=int, choices=(90, 270), help="turn each TEXT argument 90 deg so it runs across the tape")
    p.add_argument("--gap-mm", type=float, default=12.7, help="gap between rotated blocks (default 12.7 = 1/2 inch)")
    p.add_argument("--tape", type=int, default=12, choices=sorted(TAPES), help="tape width in mm")
    p.add_argument("--image", metavar="PATH",
                   help="print an image: height must be the tape's printable dots, width runs along the tape (180 dpi)")
    p.add_argument("--dry-run", action="store_true", help="build the job but don't print")
    p.add_argument("--out", help="with --dry-run: write job bytes to this file")
    p.add_argument("--device", help="device node (default: auto-detect)")
    p.add_argument("--trailer", type=int, default=protocol.TRAILER_LINES, help="blank lines after the image (default %(default)s)")
    p.add_argument("--cut", action="store_true",
                   help="append ESC E (LabelManager cut; has no effect on a 6000 -- cut is manual)")
    p.add_argument("--bar", type=int, metavar="LINES", help="test: print a solid bar of LINES lines")
    p.add_argument("--rect", type=int, metavar="DOTS", help="calibration: outline rectangle DOTS long, full band wide")
    p.add_argument("--pattern", action="store_true", help="test: bars + diagonal")
    p.add_argument("--status", action="store_true", help="send ESC A and print the reply (no print)")
    a = p.parse_args(argv)

    tape = get_tape(a.tape)
    if a.status:
        dev = a.device or device.find_device()
        print(device.query(dev, protocol.status_request()).hex(" ") or "(no reply)")
        return 0
    if a.bar:
        cols = protocol.solid_bar(tape, a.bar)
    elif a.rect:
        cols = protocol.image_columns(render_rect(a.rect, tape), tape)
    elif a.pattern:
        cols = protocol.test_pattern(tape)
    elif a.image:
        try:
            cols = protocol.image_columns(load_image(a.image), tape)
        except (OSError, ValueError) as e:
            p.error(str(e))
    elif a.text:
        if a.rotate:
            imgs = [render_rotated(t, tape, a.rotate) for t in a.text]
            img = join_with_gap(imgs, round(a.gap_mm / 25.4 * 180))
        else:
            img = render_text(" ".join(a.text), tape)
        cols = protocol.image_columns(img, tape)
    else:
        p.error("give TEXT, --image, --bar, --rect, --pattern or --status")
    job = protocol.build_job(cols, cut=a.cut, trailer=a.trailer)

    if a.dry_run:
        if a.out:
            open(a.out, "wb").write(job)
        print(f"{len(job)} bytes, {len(cols)} lines ({len(cols) / 180 * 25.4:.1f} mm of tape)", file=sys.stderr)
        return 0
    device.write(a.device or device.find_device(), job)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
