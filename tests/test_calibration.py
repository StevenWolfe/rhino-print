import runpy
from pathlib import Path

import pytest

from rhino_print import protocol
from rhino_print.geometry import TAPES

make_label = runpy.run_path(str(Path(__file__).parent.parent / "calibration" / "make_label.py"))["make_label"]


@pytest.mark.parametrize("mm", sorted(TAPES))
def test_label_fills_printable_band(mm):
    tape = TAPES[mm]
    img = make_label(tape)
    assert img.height == tape.printable
    # the start bar reaches both edges
    assert all(img.getpixel((0, y)) == 0 for y in range(img.height))
    assert len(protocol.image_columns(img, tape)) == img.width
