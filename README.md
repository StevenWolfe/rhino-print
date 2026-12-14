# rhino6000-print

Experimental Linux tool for the **DYMO Rhino 6000** (USB `0922:0016`) label printer. No other Linux support exists.

**Status: prints text on a Rhino 6000** (confirmed on hardware, 19 mm tape). The protocol is a LabelManager-style `ESC C`/`ESC D`/`SYN` raster stream.

**Cutting is manual**: the Rhino 6000 has a keypad Cut button and no auto-cutter (auto-cut is a 6500 feature), so press Cut after a print. Printing leaves a short blank tail, so the end of the text clears the cutter. Only the 19 mm tape (`--tape 18`) has been tested; other widths are in the issue tracker. See [docs/PROTOCOL.md](docs/PROTOCOL.md) for what is confirmed and what isn't, plus a log of every test print.

## Install

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[test]'
sudo install -m644 udev/99-rhino6000.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=usbmisc
```

The udev rule sets `GROUP="plugdev"` (plus `uaccess`), so members of `plugdev` can write to the `usblp` node (`/dev/usb/lpN`). The tool finds the node itself by USB ID. Re-plug the printer after installing the rule.

## Usage

```sh
rhino-print --tape 18 "hello world"                    # print (tape: 6, 9, 12, 18 [=19 mm / 3/4"], 24 mm)
rhino-print --tape 18 --rotate 90 01 02                # rotated blocks 1/2" apart (--gap-mm)
rhino-print --tape 18 --image label.png              # 1-bit art, 126 px tall for 3/4" tape
rhino-print --tape 18 "hello" --dry-run --out job.bin  # write the bytes, don't print
rhino-print --tape 18 --bar 160                        # test: solid bar, 160 lines (~22.6 mm)
rhino-print --tape 18 --pattern                        # test: alternating bars + diagonal
rhino-print --tape 18 "hi" --cut                       # also send ESC E (no effect on a 6000)
rhino-print --status                                   # send ESC A, show the reply (no print)
```

## Tests

```sh
.venv/bin/pytest
```

## Layout

- `src/rhino_print/` has `geometry.py` (tape dots from the GPD), `render.py`, `protocol.py`, `device.py` and `cli.py`.
- `reference/` has the plain-text driver files (`Rhino.inf`, `Rhino6000.gpd`, ...) from DYMO's Rhino Connect.
- `rhino-connect/` (git-ignored) is where you can put DYMO's Rhino Connect 1.4.0.412 installer if you want to re-extract the driver files. It is not distributed here (DYMO's copyrighted software). SHA-256 of the one used: `149b8d82c67ac70657876cd94500e3b7e7c4bec4b9de17a48c170263d3a37158`.

## License

The code, tests and documentation are MIT licensed (see `LICENSE`). **Exception:** the files in `reference/` are copied unmodified from DYMO's Rhino Connect driver package and remain the property of DYMO Corporation; they are included only for interoperability reference and are not covered by the MIT license. This project is not affiliated with or endorsed by DYMO.
