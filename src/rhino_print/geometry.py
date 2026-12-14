"""Tape geometry from Rhino6000.gpd (180 dpi), except where measured; see docs/PROTOCOL.md."""
from __future__ import annotations

from dataclasses import dataclass

DPI = 180
HEAD_DOTS = 128          # *MaxPrintableWidth
HEAD_BYTES = HEAD_DOTS // 8
LEAD_DOTS = 75           # *TopMargin / *BottomMargin (feed leader)


@dataclass(frozen=True)
class Tape:
    mm: int
    width: int       # physical tape width, dots
    printable: int   # printable band across the tape, dots
    offset: int | None = None  # measured position of the band in the head; None = centred

    @property
    def head_offset(self) -> int:
        """Dot offset of the printable band within the 128-dot head."""
        return (HEAD_DOTS - self.printable) // 2 if self.offset is None else self.offset


TAPES = {t.mm: t for t in (
    Tape(6, 44, 38),
    Tape(9, 64, 50),
    Tape(12, 86, 68),
    Tape(18, 136, 126, offset=2),  # measured (T10); the GPD says 112
    Tape(24, 170, 128),
)}


def get_tape(mm: int) -> Tape:
    try:
        return TAPES[mm]
    except KeyError:
        raise ValueError(f"unsupported tape width {mm} mm; choose from {sorted(TAPES)}") from None
