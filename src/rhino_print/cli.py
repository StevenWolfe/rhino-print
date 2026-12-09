from __future__ import annotations

import argparse
import sys

from . import device, protocol
from .geometry import TAPES, get_tape
from .render import render_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rhino-print", description="Experimental DYMO Rhino 6000 printing")
    p.add_argument("text", nargs="?", help="text to print")
    p.add_argument("--tape", type=int, default=12, choices=sorted(TAPES), help="tape width in mm")
    p.add_argument("--dry-run", action="store_true", help="build the job but don't print")
    p.add_argument("--out", help="with --dry-run: write job bytes to this file")
    p.add_argument("--device", help="device node (default: auto-detect)")
    p.add_argument("--cut", action="store_true",
                   help="append ESC E (LabelManager cut; has no effect on a 6000 -- cut is manual)")
    p.add_argument("--bar", type=int, metavar="LINES", help="test: print a solid bar of LINES lines")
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
    elif a.pattern:
        cols = protocol.test_pattern(tape)
    elif a.text:
        cols = protocol.image_columns(render_text(a.text, tape), tape)
    else:
        p.error("give TEXT, --bar, --pattern or --status")
    job = protocol.build_job(cols, cut=a.cut)

    if a.dry_run:
        if a.out:
            open(a.out, "wb").write(job)
        print(f"{len(job)} bytes, {len(cols)} lines ({len(cols) / 180 * 25.4:.1f} mm of tape)", file=sys.stderr)
        return 0
    device.write(a.device or device.find_device(), job)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
