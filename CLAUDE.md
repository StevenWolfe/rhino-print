# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Experimental Linux print tool for the DYMO Rhino 6000 label printer (USB `0922:0016`). No vendor or open-source Linux support exists, so the protocol was worked out from the Windows driver's plain-text files plus test prints. **`docs/PROTOCOL.md` is the source of truth**: every finding is tagged *confirmed* (with how) or *hypothesis*, and every test print is logged (T0..T6+). Keep it current and keep that labelling.

## Commands

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
.venv/bin/pytest                          # all tests
.venv/bin/pytest tests/test_protocol.py::test_job_framing   # one test
rhino-print --tape 18 "hello world" --dry-run --out job.bin # no printing
```

`rhino-print` on PATH is a symlink from `~/.local/bin` into `.venv/bin`. There is no linter configured.

## Ground rules for this repo (set by the owner)

- **Ask before every real print.** Each uses tape. State the exact command, bytes sent, expected tape use, and what to look for, then wait for the owner to report what came out. `--dry-run`, `--status` and the tests need no approval.
- Never send firmware, flash or maintenance traffic. `rhino-connect/RP6000.bin` (inside the installer) is probably firmware: don't read or send it.
- No decompiling or disassembling DYMO binaries. Use only plain-text driver files, USB descriptors, the IEEE-1284 ID and observed behaviour. DYMO's files are not in this repo: never commit them. Local copies, if present, sit in the ignored `reference/`: `Rhino.inf`, `Rhino6000.gpd`, `Rhino6500.gpd`, `Rhino6000.ini`.
- Change one print variable at a time and log each attempt in `docs/PROTOCOL.md`.
- `origin` is GitHub (`StevenWolfe/rhino-print`, the public primary); `gitea` is the archived former primary (`git.lobot.io/steve/rhino-print`). Direct commits to `main` are fine for now. No binaries in `main`: the DYMO installer was removed from history, and the full original history including the installer (git-lfs) is on the `archive/with-installer` branch. Issues are tracked on GitHub (`gh`); the Gitea repo is archived and read-only. Never push `archive/with-installer` to GitHub (it was deleted there on purpose).

## Architecture

Data flow: `render.py` (text -> 1-bit Pillow image) -> `protocol.py` (image -> bytes) -> `device.py` (write to the usblp node). `cli.py` wires them and handles `--dry-run`, `--bar`, `--pattern`, `--status`, `--rotate`, `--image`.

Things that take more than one file to see:

- **Image axes are fixed by the hardware.** Image *x* runs along the tape (one raster line per column, 1/180"); image *y* runs across the tape. The image height must equal `Tape.printable` from `geometry.py`. `Tape.head_offset` places the band in the 128-dot (16-byte) head: centred on the head unless a measured `offset` is set (18 is 126 dots at offset 2, from T10; the GPD says 112). Rotated text (`render_rotated`) is drawn sideways, then rotated 90 degrees to fit.
- **Wire format** (confirmed on hardware): `ESC C 00`, `ESC D 10`, then per column `SYN` + 16 bytes, then blank `SYN` lines. Within a byte the first dot is the **LSB** (`LSB_FIRST`). MSB-first scrambled glyphs in 8-dot bands (T5). It's the LabelManager-family protocol (compare labelle), not something the GPD spells out.
- **The trailer matters.** The printer holds back the tail of a job until it feeds, so `TRAILER_LINES` blank lines are appended (108, which balances the blank tape at both ends; T12); without them the end of the last label appears at the start of the next job (T5).
- **Tape naming.** `--tape` takes the GPD's sizes 6, 9, 12, 18, 24. `18` is the 3/4" (19 mm) tape (136-dot width). Only that size has been tested on hardware (see issue #6).
- **Cutting is manual.** The 6000 has a keypad Cut button and no auto-cutter (auto-cut is a 6500 feature). `ESC E` never cut anything, so it is only sent with `--cut`.
- **Why the GPD has few command bytes:** the real byte stream comes from the OEM plugin DLL (`rhino6000.dll`), which is off limits. The GPD only provides geometry and `ESC C n` tape colours.
- **Device discovery:** `device.find_device()` matches the usblp node by USB id through sysfs. The node number varies (`lp3` here), so never hardcode `/dev/usb/lp0`. `udev/99-rhino6000.rules` sets `GROUP="plugdev"` (the `uaccess` tag alone fails without a logind session).
- Unit tests only pin the code to the hypothesised stream; they can't prove the printer agrees. Hardware prints are the real check.
