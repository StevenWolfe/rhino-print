import errno

import pytest

from rhino_print import cli, device, protocol


@pytest.fixture
def printer(monkeypatch):
    """A fake device; `fail` lists which writes (by number) are interrupted."""
    class Fake:
        jobs: list = []
        fail: set = set()

    fake = Fake()
    fake.jobs, fake.fail = [], set()

    def write(path, data):
        fake.jobs.append(data)
        if len(fake.jobs) in fake.fail:
            raise device.PrintInterrupted(errno.EIO, "Input/output error", path)

    monkeypatch.setattr(device, "write", write)
    monkeypatch.setattr(device, "wait_until_ready", lambda path=None, reappear=0: "/dev/fake")
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    return fake


def test_interrupted_print_feeds_once_and_fails(printer, capsys):
    printer.fail = {1}
    assert cli.main(["--tape", "18", "--bar", "10"]) == 1
    assert printer.jobs[1:] == [protocol.feed_job()]
    assert "Press Cut" in capsys.readouterr().err


def test_failed_feed_says_how_to_do_it_by_hand(printer, capsys):
    printer.fail = {1, 2}
    assert cli.main(["--tape", "18", "--bar", "10"]) == 1
    assert len(printer.jobs) == 2
    assert "--tape 18 --feed" in capsys.readouterr().err


def test_feed_option_sends_only_blank_lines(printer):
    assert cli.main(["--tape", "18", "--feed"]) == 0
    job, = printer.jobs
    assert job == protocol.feed_job()
    assert job.count(protocol.SYN) == protocol.TRAILER_LINES


def test_missing_printer_is_a_message_not_a_traceback(monkeypatch, capsys):
    def missing():
        raise FileNotFoundError("not found")

    monkeypatch.setattr(device, "find_device", missing)
    assert cli.main(["--tape", "18", "--bar", "10"]) == 1
    assert "not found" in capsys.readouterr().err


def test_waits_for_a_newly_connected_printer(monkeypatch, tmp_path):
    ages = iter([1.0, 6.0, 11.0])
    slept = []
    monkeypatch.setattr(device, "connected_seconds", lambda path: next(ages))
    monkeypatch.setattr(device.time, "sleep", slept.append)
    assert device.wait_until_ready(str(tmp_path)) == str(tmp_path)
    assert len(slept) == 2


def test_write_errors_after_open_are_interruptions(monkeypatch, tmp_path):
    def fail(fd, data):
        raise OSError(errno.EIO, "Input/output error")

    path = tmp_path / "lp"
    path.touch()
    monkeypatch.setattr(device.os, "write", fail)
    with pytest.raises(device.PrintInterrupted):
        device.write(str(path), b"x")
