# DYMO Rhino 6000 protocol notes

Every finding is tagged **confirmed** (with how) or **hypothesis**.

## Phase 1: device identification (2026-12-09)

| Finding | Status |
|---|---|
| USB ID `0922:0016`, "Dymo-CoStar Corp. Rhino 6000" | **confirmed** (`lsusb`) |
| USB 2.0 descriptor, full speed (12 Mbps), 1 configuration, 1 interface | **confirmed** (`lsusb -v`) |
| Interface 0: class 7 (Printer), subclass 1, protocol 2 (bidirectional) | **confirmed** (`lsusb -v`) |
| Bulk OUT `0x02`, bulk IN `0x82`, both 64-byte max packet | **confirmed** (`lsusb -v`) |
| Self-powered, MaxPower 100 mA, bcdDevice 1.00 | **confirmed** (`lsusb -v`) |
| Strings: manufacturer "Dymo", product "Rhino 6000". The serial is in the descriptor but not recorded here. | **confirmed** |
| `usblp` bound it as `/dev/usb/lp3` (not lp0), `root:lp 0660`. User `steve` is not in group `lp`, so a udev rule is needed. | **confirmed** (`ls -l`, `id`) |
| IEEE-1284 ID: `MFG:DYMO;CMD: ;MDL:Rhino 6000;CLASS:PRINTER;DESCRIPTION:Rhino 6000;SERN:<serial>`. **`CMD:` is empty**, so the device ID names no command language. | **confirmed** (`/sys/class/usbmisc/lp*/device/ieee1284_id`) |

Notes:
- `lsusb -v` couldn't open the device (permissions), but the descriptors above printed anyway.
- `dmesg` was unreadable without privileges, so usblp binding is inferred from the lp node.
- The device node number can change between plugs. The tool must auto-detect it.

## Phase 2: Windows driver mining

Not started. Needs the Rhino Connect installer or the standalone driver package from the user.

Hypothesis A: `Rhino.inf` is a Unidrv minidriver with a plain-text GPD.
Hypothesis B: the protocol resembles the labelle LabelManager ESC raster protocol.

## Phase 2: Windows driver mining (2026-12-09)

Source: `rhino-connect/RHINOConnectSoftware-1.4.0.412.exe` (SHA-256 `149b8d82c67ac70657876cd94500e3b7e7c4bec4b9de17a48c170263d3a37158`, 93,382,824 bytes; not distributed with this repo). It unpacks with `7z` to an MSI, which unpacks to `RhinoSetup.cab`. The findings below come from its plain-text files. Those files are DYMO's and are not included here; extract them from the installer to check a finding.

Extracted but **not read or decompiled**: `rhino6000.dll`, `rhino6000mon.dll` (the Unidrv OEM render plugin and language monitor), `lmui.dll`, `RhinoExt.dll`, `RhinoPro.exe`, and `RP6000.bin` (1.5 MB, likely firmware, so left untouched).

| Finding | Status |
|---|---|
| `Rhino.inf` v1.2.0.829 (2007-08-29) is a Unidrv minidriver. Hardware ID `USBPRINT\DYMORhino_600040BE` is the 6000, `..._650041AE` is the 6500. | **confirmed** (read `Rhino.inf`) |
| Hypothesis A holds: there is a plain-text GPD, `Rhino6000.gpd`. | **confirmed** |
| **The GPD has no command bytes for the raster stream.** `CmdStartDoc`, `CmdEndPage`, `CmdEndDoc`, `CmdEndJob`, `CmdSendBlockData`, the page-size selects and the label-width selects all have `*Cmd: ""`. The OEM plugin `rhino6000.dll` (registered in `Rhino6000.ini` as `OEMDriverFile1`, with `lmui.dll` as `OEMConfigFile1`) generates the byte stream. | **confirmed** (read GPD and INI) |
| Only non-empty commands: tape colour `ESC C n` (`<1B>C<nn>`). n=0 black on white, 1 blue, 2 red, 3 silver, 4 yellow, 5 gold, 6 green, 7 fluorescent green, 8 fluorescent red, 9 white on clear, 10 white on black, 11 blue on white, 12 red on white. | **confirmed** (GPD text) |
| The GPD labels its custom features "LM400 Custom Features", so the firmware is derived from the LabelManager 400 family. | **confirmed** (GPD comment). The protocol implication is a **hypothesis**. |
| `*MasterUnits` is 180x180 dpi. `*OutputDataFormat: H_BYTE` (horizontal bytes). Orientation defaults to `LANDSCAPE_CC270`, so the page is rotated 270° and the tape runs along the page's long axis. `*RotateRaster?: FALSE`. | **confirmed** (GPD) |
| Max printable width across the tape is 128 dots (`MaxPrintableWidth`), which is 16 bytes and 18.06 mm. Top and bottom margins are 75 dots (10.6 mm) each. The minimum length is 152 dots and the maximum is 32000. | **confirmed** (GPD) |

Tape geometry, in dots at 180 dpi, from the `PaperSize` options:

| Tape | Tape width | Printable | Origin | Head offset (128-dot head) |
|---|---|---|---|---|
| 6 mm | 44 | 38 | 3 | 45 |
| 9 mm | 64 | 50 | 7 | 39 |
| 12 mm | 86 | 68 | 9 | 30 |
| 18 mm | 136 | 112 | 12 | 8 |
| 24 mm | 170 | 128 | 21 | 0 |

Head offset = tape-width/2 centred in a 170-dot frame, plus origin, minus 21. In every row the printable band is centred on the 128-dot head. This is a **hypothesis** derived from the numbers. It is consistent across all five widths. The task statement lists a 19 mm tape, but the GPD says 18 mm, so I'm using 18 mm until measured.

The Rhino 6500 GPD differs from the 6000 only in names and an added `CutOptions` feature (cut at page end vs chain marks). **confirmed** (diff).

### Comparison with labelle's LabelManager protocol

Read from `labelle/lib/devices/dymo_labeler.py`:

| Command | labelle | Rhino status |
|---|---|---|
| `ESC A` | status request | **hypothesis** (not yet tried) |
| `ESC B n` | dot tab (bias, in bytes) | **hypothesis** |
| `ESC C n` | tape colour | **confirmed** to exist in the Rhino GPD |
| `ESC D n` | bytes per line | **hypothesis** |
| `ESC E` | cut | **hypothesis** |
| `SYN` (0x16) + n bytes | one raster line (one tape-length column), MSB first | **hypothesis** |
| `SYN` x N | N blank lines | **hypothesis** |

Differences: labelle's head is 64 dots (8 bytes, for 12 mm tape) and the Rhino head is 128 dots (16 bytes). Labelle expects pyusb, status polling and chunking at 200 lines. We don't yet know whether the Rhino needs any of these. The raw command bytes remain unconfirmed until a print works or a USB capture is made. The first test prints are what will confirm or refute this.

**Decision:** new repo (this one), not a labelle fork. The geometry differs and labelle has no Rhino support to extend.

## Phase 4: implementation state (2026-12-09; the first version, superseded by "Current protocol" below)

`src/rhino_print/` implements the hypothesised stream: `ESC C 00`, `ESC D 10h`, then `SYN` + 16 bytes per raster line (one image column per line, MSB first, printable band centred on the 128-dot head), then `ESC E` to cut. Unit tests cover bit order, padding, centring, orientation and framing. The tests only check that the code matches the hypothesis, **not** that the printer agrees.

## Phase 5: hardware test log

No prints attempted yet. Planned order (each needs user approval):
0. `rhino-print --status` (`ESC A`, no tape used) to see whether the printer replies.
1. `--bar 40` (about 5.6 mm of tape).
2. `--pattern` (about 38 mm).
3. `"hello world"`.
Open questions: lead and trail feed (the GPD says 75 dots), whether the Rhino wants chunked writes with status polling, tape alignment on the head, and which direction the image runs along the tape.

### Test log (T1 and T2 were run before the bit order was fixed in T6)
- **T0 `rhino-print --status` (2026-12-09):** sent `1b 41` (`ESC A`) over `/dev/usb/lp3`; reply was a single byte `0x40`. **Confirmed:** the printer answers `ESC A` with a status byte, so this much of the LabelManager-style protocol is plausible. Meaning of `0x40` is **unknown** (probably "idle/ready", with other bits for errors; need more samples, e.g. with no tape or cover open). Not yet shown that `ESC A` is special rather than any input being answered. No tape used.
- **T1 `--tape 18 --bar 40` (2026-12-09), 19 mm (3/4") tape loaded:** 688 bytes (`ESC C 0`, `ESC D 16`, 40x `SYN`+16 bytes, `ESC E`). Result: **nothing printed, no cut.** The display showed "PC connected" for about 1 s. Status byte after: `0x40`. The printer accepted the job but did nothing visible. The cause is **unknown**; the leading hypothesis is a minimum label length (40 lines is 5.6 mm; the GPD's custom-size minimum is 152 dots). Another possibility is that `ESC E` isn't what triggers the print or cut.
- **T2 `rhino-print hi` (default `--tape 12` geometry: 68-dot band, offset 30, on 19 mm tape), 81 lines + `ESC E`:** **printed a "slightly messy" "hi", and did not cut.** **Confirmed:** `ESC D`/`SYN` + 16-byte raster lines print. So the line format is right in broad terms. **Not confirmed:** `ESC E` as a cut (no cut in T2). It's still unknown why T1 didn't print, whether the "messy" quality is orientation, bit-order or offset, and why T1 and T2 behaved differently.
  Note: the printable band was the 12 mm one, not the 18 mm one, so any offset or clipping on the loaded tape is expected here.
- **T3 `--tape 18 --bar 160` (19 mm tape; 112-dot band, offset 8):** **printed.** **Correction to T1:** the 40-line bar in T1 *had* printed, but was too short for the user to see, so the minimum-length hypothesis is **refuted**. The bar was a little under 7/8" (160 lines at 180 dpi = 0.889"), so **confirmed: raster lines are 180 dpi along the tape**. It was almost centred across the tape (close enough), so the centred-band hypothesis is **roughly confirmed**. **Still no cut**, and the screen only said "PC connected". Two faint horizontal (along-tape) lines, about 1 dot thick, were visible: unexplained, minor (head segment seam or edge effect are the candidates; **hypothesis**).
  **`ESC E` does not cut a Rhino 6000** (T1-T3). Only the 6500 GPD has a cut-options feature, so the 6000 may have a manual cutter only. That is a **hypothesis** to check against the unit and the user guide (`RhinoUserGuide.en` is in the installer).
  User guide (`RhinoUserGuide.en`, from the installer, read with `pdftotext`): the 6000 has a keypad **Cutter button** that cuts the tape, plus a "pause to cut between labels" setting. **Confirmed** (guide text) that a cutter button exists. Whether a PC job can trigger a cut is **unknown**; the keypad is locked while "PC connected".
- **T4 `--tape 18 --pattern` (19 mm tape; 144 lines: 4x8-line blocks bar/gap/bar/gap, then a single-dot diagonal of 112 lines):** Two bars appeared, as expected. **Confirmed: alternating line blocks print correctly.** The single-dot diagonal was "99% invisible" (about 25 tiny dots visible), starting at the **right** edge and ending at the **centre**. Single isolated dots probably transfer poorly, so bit order and orientation from this test are **inconclusive**. The two faint horizontal lines from T3 did not recur, so they were likely a one-off. Nothing at the band edges. **No cut** (third job in a row).
  Observed: the diagonal's first dots (image y=0, the MSB of the first head byte) land on the right edge as the user views the tape. The user's viewing direction relative to the feed isn't recorded, so this doesn't pin down mirroring. Next test uses asymmetric text (T5).
- **T5 `--tape 18 "hello world"` (MSB-first, no trailer; 681 lines + `ESC E`):** Text orientation is **confirmed correct**: upright and reading left to right along the tape, not mirrored. Quality was poor: vertical strokes were crisp, but curves and horizontals were scrambled in bands, with stray dashes above and below the text. That pattern fits a **reversed bit order within each byte** (**hypothesis**; 8-dot groups flipped). Strokes that run across the tape survive such a flip, which fits. Also: the end of the T4 diagonal and the final "d" of this job came out only after the next job started. **Hypothesis:** the printer holds back the last part of a job (about a quarter inch plus a bit) until it has fed, so every job needs trailing blank lines. **Still no cut** (fourth job).
  Changes for T6 (two independent variables, with visually separate effects): `LSB_FIRST = True` in `pack_column`, and 64 blank trailer lines (0.36 in) before `ESC E`.
- **T6 `--tape 18 "hello world"` (LSB-first, 64-line blank trailer, `ESC E` still sent):** **Success: readable, correctly oriented, clean curves; the final "d" and the earlier job's leftovers completed; a reasonably short tail.** A few stray missing dots (probably the head or ribbon; not investigated). **No cut.**
  **Confirmed:** bit order within each byte is **LSB first** (the first dot is bit 0), because the same image went from scrambled to clean when only that and the trailer changed. The trailer was needed to flush the job's tail (**confirmed** by the "d" completing, though the two changes were made together).
  **Confirmed (RhinoHelp.en, from the installer):** "Auto-cut ... only available when the RHINO 6500 printer is the currently selected printer." **The 6000 has no auto-cutter**; the task statement's claim was wrong for this model. Cutting is the keypad Cut button, so `ESC E` is not sent by default (`--cut` adds it). Whether `ESC E` does anything on a 6000 is **unknown**, and it was never observed to.

### Interrupted print just after plug-in (2026-12-14)

A print started about 5 s after the printer was plugged in put out a very short piece of tape, then `os.write` failed with `EIO`; the same command worked on a second try. Kernel log: `usblp3: nonzero write bulk status received: -108`, `usblp3: removed`, then re-added. At that second AppArmor logged the CUPS `usb` backend (probing for `udev-configure-printer`). **Hypothesis:** the backend detaches `usblp` to probe, killing the write; the same remove and re-add appears about 5 s after every plug-in. `rhino-print` now waits for 10 s of `power/connected_duration`, and after a failed write sends a feed job (16 NULs, then 108 blank lines). The feed has **not yet been tried** on a real interrupted print.

## Current protocol (working)
```
ESC C 00         tape colour 0 (GPD: black on white)
ESC D 10         16 bytes per raster line
SYN + 16 bytes   one raster line (one 1/180" column along the tape); bit 0 (LSB) of byte 0 is the first dot;
                 the 128-dot head is filled with the tape's printable band centred
SYN + 16x00      x108 blank trailer lines, so the end of the job feeds out and both ends match (T12)
```
Image x runs along the tape; text reads left to right. Open items: stray missing dots; other tape widths untested; whether `ESC A` bit meanings (`0x40` = idle) matter; whether `ESC D` / `ESC C` are even required.
- **T7 `--tape 18 --rotate 90 01 02` (rotated 90 deg CCW, blocks 90 lines apart, 64-line trailer, no `ESC E`):** **Success.** Both numbers readable, filling the tape width, reading bottom to top; ink clean; gap measured about 1/32" over 1/2" (close enough). **Confirmed:** rotated text works with no new protocol bytes (it is an image transform).

## State at end of first session (2026-12-09)
Working: text, rotated text, solid bar and test pattern on **19 mm tape only**. Not done / open (GitHub issues): other tape widths (#1), cable wraps and other tape types (#2), status byte decoding (#3), whether `ESC C`/`ESC D` are required, stray missing dots, trailer length (#4). Cutting is manual (keypad button). The plan's "prints and cuts" goal is therefore met only as "prints"; the 6000 has no auto-cutter. The 18 mm entry in the GPD is the 19 mm (3/4") tape.

- **T8 `--tape 18 --rect 300` (outline rectangle, 300 lines x 112 dots, 2-dot lines, 64-line trailer):** The end of the rectangle was cut off. **Correction:** my first explanation (the trailer was too short for ink that runs to the last line) was **wrong**. The user later found the tape/ribbon had run out (zero left), which is the more likely cause. Trailer length is **not** shown to be a problem; 64 lines stays the default (T6). **Measured width: about 1/64" under 5/8" (0.609", from the user's ruler), almost centred.** 112 dots / 0.609" is about 184 dpi across the tape (**hypothesis**: within the error of a 1/64" ruler; nominal is 180 dpi). The length was not measurable.
- **T9 same, run with a 96-line trailer trial:** the printer was out of tape/ribbon, so **no valid result**. The trial value was reverted; the `--trailer` option stays.
- **T10 `--tape 24 --image cal.png` (2026-12-14), 19 mm tape:** a 128-row calibration strip (468 lines): a full-height bar, bars starting 0, 2, ... 14 dots in from each edge of the head, and two QR codes (100 and 116 dots, 4 dots per module). Measured from a photo, against the tape width: the top bars starting at rows 0 and 2 printed nearly the same length (row 0 very slightly longer), so **the first one or two rows do not print**. Every bottom step was distinct, so **row 127 prints**. White margins were about 4.5 dots above row 2 and 4 dots below row 127. **Confirmed:** 126 rows (2..127) are usable on this tape, not the GPD's 112, and they sit centred on it. The 116-dot QR code printed whole and decoded from the photo. The 18 mm geometry is now 126 dots at head offset 2.
- **T11 `--tape 18 --image calibration.png --trailer 150` (2026-12-14), 19 mm tape:** image from `calibration/make_label.py --tape 18` (310 lines x 126 dots; 7826 bytes). The job was accepted; status `0x40` before and after. No feed or cut beforehand (tape as left by the last cut). **Result (photo with a steel rule):** printed whole, all five edge steps included, so **confirmed:** the 126-row band reaches to about 4 dots (0.6 mm) from each tape edge, equally top and bottom; tape measured about 0.74". **Ends are unequal:** about 7.6 mm (54 dots) blank before the start bar and 13.7 mm (97 dots) after the end bar. The sum matches the 150-line trailer, so the head-to-cutter distance is about 54 dots, not the GPD's 75 (**measured from one photo**), and a trailer of about 108 should balance the ends (**hypothesis**, not yet printed). A few 1-dot white lines run across the tape through the QR code, absent from the image; cause unknown (issue #4). QR scan not yet reported.
- **T12 `--tape 24 --image probe.png --trailer 108` (2026-12-14), 19 mm tape:** the T11 label placed at head rows 2..127 (the same rows as `--tape 18`), plus a test line in head rows 0-1, 16 lines long (lines 8-23, between the start bar and the first edge step). 310 lines x 128 rows; 7112 bytes. Two changes from T11: the line (top edge) and the trailer (150 to 108, end margins). Expected: no visible line (T10), and about 54 dots (7.6 mm) blank at both ends. Status `0x40` before and after. **Result (photo with a steel rule; the owner reports the QR code scans):** blank tape about 7.6 mm before and 7.9 mm after, so **confirmed:** a 108-line trailer balances the ends, and it is now the default. **The test line printed**, faint and only about 1 dot thick, full 16-line length, just outside the 0 step. So at least one of head rows 0-1 prints (probably row 1; which one is a **hypothesis**), contrary to the expectation from T10. The geometry stays at 126 rows, offset 2: the extra row prints weakly and would make the edge margins unequal.
