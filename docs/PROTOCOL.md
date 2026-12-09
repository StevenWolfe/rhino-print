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
