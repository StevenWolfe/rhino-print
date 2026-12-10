from PIL import Image

from rhino_print import protocol
from rhino_print.cli import main
from rhino_print.geometry import HEAD_BYTES, get_tape


def test_pack_bit_order():
    assert protocol.pack_column([1], 0, lsb_first=False)[0] == 0x80
    assert protocol.pack_column([1], 7, lsb_first=False)[0] == 0x01
    assert protocol.pack_column([1], 0, lsb_first=True)[0] == 0x01
    assert protocol.pack_column([1], 7, lsb_first=True)[0] == 0x80
    assert protocol.pack_column([1], 8, lsb_first=True)[:2] == b"\x00\x01"


def test_pack_padding_to_head_width():
    col = protocol.pack_column([1] * 8, 0)
    assert len(col) == HEAD_BYTES and col[0] == 0xFF and set(col[1:]) == {0}


def test_printable_band_centred():
    t = get_tape(12)
    col = protocol.pack_column([1] * t.printable, t.head_offset)
    assert col[0] == 0 and col[3] == 0xC0 and col[-1] == 0  # offset 30 -> bits 30,31 in byte 3


def test_image_columns_orientation():
    t = get_tape(6)
    img = Image.new("1", (3, t.printable), 1)
    img.putpixel((1, 0), 0)  # column 1, top dot
    cols = protocol.image_columns(img, t)
    assert len(cols) == 3 and cols[0] == cols[2] == bytes(HEAD_BYTES)
    assert cols[1] == protocol.pack_column([1] + [0] * (t.printable - 1), t.head_offset)


def test_job_framing():
    cols = [bytes(range(16)), bytes(16)]
    job = protocol.build_job(cols, trailer=0, cut=True)
    assert job[:6] == b"\x1bC\x00\x1bD\x10"
    assert job[6] == 0x16 and job[7:23] == cols[0] and job[23] == 0x16
    assert job.endswith(b"\x1bE")
    assert len(job) == 6 + 2 * 17 + 2
    assert not protocol.build_job(cols, trailer=0).endswith(b"\x1bE")


def test_dry_run_matches_build(tmp_path):
    out = tmp_path / "job.bin"
    assert main(["--tape", "12", "--bar", "10", "--dry-run", "--out", str(out)]) == 0
    t = get_tape(12)
    assert out.read_bytes() == protocol.build_job(protocol.solid_bar(t, 10))


def test_text_dry_run(tmp_path):
    out = tmp_path / "job.bin"
    assert main(["--tape", "24", "hello world", "--dry-run", "--out", str(out)]) == 0
    data = out.read_bytes()
    assert data.startswith(b"\x1bC\x00\x1bD\x10") and not data.endswith(b"\x1bE")
    assert (len(data) - 6) % 17 == 0
    assert data[-17:] == b"\x16" + bytes(16)  # trailer


def test_rotated_blocks_and_gap():
    from rhino_print.render import join_with_gap, render_rotated
    t = get_tape(18)
    a, b = render_rotated("01", t), render_rotated("02", t)
    assert a.height == b.height == t.printable
    img = join_with_gap([a, b], 90)
    assert img.width == a.width + b.width + 90 and img.height == t.printable
    assert all(img.getpixel((a.width + i, y)) == 1 for i in range(90) for y in range(0, t.printable, 7))


def test_rect_dimensions():
    from rhino_print.render import render_rect
    t = get_tape(18)
    img = render_rect(300, t)
    assert img.size == (300, t.printable)
    assert img.getpixel((0, 50)) == 0 and img.getpixel((299, 50)) == 0 and img.getpixel((150, 50)) == 1
    assert img.getpixel((150, 0)) == 0 and img.getpixel((150, t.printable - 1)) == 0
