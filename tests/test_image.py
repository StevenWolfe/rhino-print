from PIL import Image

from rhino_print import cli, protocol
from rhino_print.render import load_image


def test_load_image_thresholds_and_flattens_alpha(tmp_path):
    img = Image.new("RGBA", (3, 1), (0, 0, 0, 0))
    img.putpixel((1, 0), (100, 100, 100, 255))
    img.putpixel((2, 0), (200, 200, 200, 255))
    img.save(tmp_path / "a.png")
    out = load_image(str(tmp_path / "a.png"))
    assert [out.getpixel((x, 0)) != 0 for x in range(3)] == [True, False, True]


def test_cli_image_dry_run(tmp_path):
    Image.new("1", (10, 126), 0).save(tmp_path / "a.png")
    out = tmp_path / "job.bin"
    assert cli.main(["--tape", "18", "--image", str(tmp_path / "a.png"), "--dry-run", "--out", str(out)]) == 0
    assert out.read_bytes().count(protocol.SYN) >= 10
