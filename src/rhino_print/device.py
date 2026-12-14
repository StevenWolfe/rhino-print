"""Find and talk to the printer through the usblp node."""
from __future__ import annotations

import glob
import os
import select
import sys
import time

VID_PID = ("0922", "0016")
# About 5 s after plug-in, CUPS probes the printer and takes it from usblp for a moment,
# which kills a write in progress. Don't start one before then.
SETTLE_S = 10.0


class PrintInterrupted(OSError):
    """A write failed after the device was opened, so part of the job may have printed."""


def find_device() -> str:
    for sys_dir in sorted(glob.glob("/sys/class/usbmisc/lp*")):
        node = os.path.join(sys_dir, "device")
        try:
            usb = os.path.dirname(os.path.realpath(node))
            vid = open(os.path.join(usb, "idVendor")).read().strip()
            pid = open(os.path.join(usb, "idProduct")).read().strip()
        except OSError:
            continue
        if (vid, pid) == VID_PID:
            return "/dev/usb/" + os.path.basename(sys_dir)
    raise FileNotFoundError("Rhino 6000 (0922:0016) not found via usblp")


def connected_seconds(path: str) -> float | None:
    """Seconds since the printer behind `path` was plugged in, or None if unknown."""
    usb = os.path.dirname(os.path.realpath(f"/sys/class/usbmisc/{os.path.basename(path)}/device"))
    try:
        with open(os.path.join(usb, "power", "connected_duration")) as f:
            return int(f.read()) / 1000
    except (OSError, ValueError):
        return None


def wait_until_ready(path: str | None = None, reappear: float = 0) -> str:
    """Return the device node, once it has been connected for SETTLE_S.

    A missing printer is an error, unless `reappear` gives it that many seconds to come back.
    """
    deadline = time.monotonic() + reappear
    told = False
    while True:
        try:
            node = path or find_device()
            if not os.path.exists(node):
                raise FileNotFoundError(f"{node} does not exist")
        except FileNotFoundError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.5)
            continue
        age = connected_seconds(node)
        if age is None or age >= SETTLE_S:
            return node
        if not told:
            print("rhino-print: printer was just connected; waiting for it to settle...", file=sys.stderr)
            told = True
        time.sleep(min(SETTLE_S - age, 1.0))


def write(path: str, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY)
    try:
        view = memoryview(data)
        while view:
            try:
                view = view[os.write(fd, view):]
            except OSError as e:
                raise PrintInterrupted(e.errno, e.strerror, path) from e
    finally:
        os.close(fd)


def query(path: str, data: bytes, timeout: float = 2.0) -> bytes:
    """Write `data`, then read whatever comes back within `timeout`."""
    fd = os.open(path, os.O_RDWR | os.O_NONBLOCK)
    try:
        os.write(fd, data)
        buf = b""
        while select.select([fd], [], [], timeout)[0]:
            chunk = os.read(fd, 512)
            if not chunk:
                break
            buf += chunk
            timeout = 0.3
        return buf
    finally:
        os.close(fd)
