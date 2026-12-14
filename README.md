# rhino6000-print

Experimental Linux tool for the **DYMO Rhino 6000** (USB `0922:0016`) label printer. No other Linux support exists.

**Status: prints text on a Rhino 6000** (confirmed on hardware, 19 mm tape). The protocol is a LabelManager-style `ESC C`/`ESC D`/`SYN` raster stream.

**Cutting is manual**: the Rhino 6000 has a keypad Cut button and no auto-cutter (auto-cut is a 6500 feature), so press Cut after a print. Printing leaves a short blank tail, so the end of the text clears the cutter. It has only been used with 19 mm (3/4") tape (`--tape 18`) on a single printer, so your mileage may vary. Other widths need calibrating first (none on hand here; see the issue tracker). See [docs/PROTOCOL.md](docs/PROTOCOL.md) for what is confirmed and what isn't, plus a log of every test print.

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
rhino-print --tape 18 --feed                           # feed blank tape (~15 mm), e.g. after a failed print
rhino-print --status                                   # send ESC A, show the reply (no print)
```

**Just after plug-in,** CUPS probes the printer and briefly takes it away from the driver, so `rhino-print` waits until it has been connected for 10 seconds. If a write fails anyway, it feeds the tape clear: press Cut and print again. It does not reprint by itself.

## Calibration

`calibration/make_label.py` draws a test label sized for your tape. Check it on a new printer or tape width before relying on the output. Run it from the venv:

```sh
.venv/bin/python calibration/make_label.py --tape 18      # writes calibration.png
rhino-print --tape 18 --image calibration.png
```

Press Cut without feeding any further, lay the label next to a ruler and photograph it straight on. Check:

- **Edges:** the two lines and the bars should print whole, with equal white above and below. The pairs of small blocks step inwards from each edge, and the number between each pair is its distance in dots (0, 2, 4, 6, 8); if the outer ones are missing, the first whole one shows how far in printing starts.
- **Ends:** the blank tape before the start bar and after the end bar should match. The default trailer (108 lines) gave about 7.6 mm and 7.9 mm on the unit tested; adjust with `--trailer` if yours differ.
- **Detail:** the QR code should scan, and the small table-flip text should be readable.

Record what you find in [docs/PROTOCOL.md](docs/PROTOCOL.md) and adjust `TAPES` in `src/rhino_print/geometry.py`. Only 19 mm has measured values; the other sizes are the driver file's. On tapes of 12 mm and under, the QR code is probably too small to scan. The script needs the DejaVu and Noto Sans CJK fonts.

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
