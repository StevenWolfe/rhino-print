# rhino6000-print

Experimental Linux tool for the **DYMO Rhino 6000** (USB `0922:0016`) label printer. No other Linux support exists.

**Status: untested on hardware.** The command bytes are a hypothesis (a LabelManager-style ESC/SYN raster protocol). See [docs/PROTOCOL.md](docs/PROTOCOL.md) for what is confirmed and what isn't, plus a log of every test print.

## Install

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
sudo install -m644 udev/99-rhino6000.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=usbmisc
```

The udev rule sets `GROUP="plugdev"` (plus `uaccess`), so members of `plugdev` can write to the `usblp` node (`/dev/usb/lpN`). The tool finds the node itself by USB ID. Re-plug the printer after installing the rule.

## Usage

```sh
rhino-print --tape 12 "hello world"                    # print (tape: 6, 9, 12, 18, 24 mm)
rhino-print --tape 12 "hello" --dry-run --out job.bin  # write the bytes, don't print
rhino-print --tape 12 --bar 40                         # test: solid bar, 40 lines (~5.6 mm)
rhino-print --tape 12 --pattern                        # test: alternating bars + diagonal
rhino-print --status                                   # send ESC A, show the reply (no print)
```

## Tests

```sh
.venv/bin/pytest
```

## Layout

- `src/rhino_print/` has `geometry.py` (tape dots from the GPD), `render.py`, `protocol.py`, `device.py` and `cli.py`.
- `reference/` has the plain-text driver files (`Rhino.inf`, `Rhino6000.gpd`, ...) from DYMO's Rhino Connect.
- `rhino-connect/` has the original installer, stored with git-lfs.
