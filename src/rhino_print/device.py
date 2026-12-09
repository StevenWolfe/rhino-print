"""Find and talk to the printer through the usblp node."""
from __future__ import annotations

import glob
import os
import select

VID_PID = ("0922", "0016")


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


def write(path: str, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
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
