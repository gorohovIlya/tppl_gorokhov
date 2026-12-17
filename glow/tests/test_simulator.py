import pytest

import simulator


class SimSerial:
    def __init__(self, chunks):
        self.chunks = list(chunks)
        self.written: list[bytes] = []
        self.closed = False

    def write(self, data: bytes):
        self.written.append(data)
        return len(data)

    def read(self, size: int):
        if not self.chunks:
            raise KeyboardInterrupt
        return self.chunks.pop(0)

    def close(self):
        self.closed = True


def chunks(text: str) -> list[bytes]:
    return [char.encode() for char in text]


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        ("F" + "FF0000" * 8, True),
        ("F" + "000000" * 8, True),
        ("X" + "FF0000" * 8, False),
        ("F" + "FF0000" * 7, False),
        ("F" + "ZZ0000" + "FF0000" * 7, False),
        ("F" + "FF0000" * 9, False),
        ("F" + "GG0000" * 8, False),
        ("", False),
    ],
)
def test_is_valid_frame(frame, expected):
    assert simulator.is_valid_frame(frame) is expected


def test_main_without_arguments(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["simulator.py"])
    simulator.main()

    output = capsys.readouterr().out
    assert "Usage: python arduino_emulator.py <порт>" in output
    assert "Example: python arduino_emulator.py /dev/pts/3" in output


def test_main_valid_frame(monkeypatch, capsys):
    fake = SimSerial([b"", *chunks("F" + "FF0000" * 8 + "\n")])
    monkeypatch.setattr("sys.argv", ["simulator.py", "/dev/pts/3"])
    monkeypatch.setattr(simulator.serial, "Serial", lambda **kwargs: fake)

    simulator.main()

    assert fake.written == [b"READY\n", b"OK\n"]
    assert fake.closed is True
    output = capsys.readouterr().out
    assert "Send: READY" in output
    assert "Running" in output
    assert "Stopped." in output


def test_main_invalid_and_long_frames(monkeypatch, capsys):
    invalid = "X" + "FF0000" * 8
    too_long = "F" + "FF0000" * 8 + "A"
    fake = SimSerial(chunks(invalid + "\n\r" + too_long + "\n"))
    monkeypatch.setattr("sys.argv", ["simulator.py", "COM3"])
    monkeypatch.setattr(simulator.serial, "Serial", lambda **kwargs: fake)

    simulator.main()

    assert fake.written == [b"READY\n", b"ERR\n", b"ERR\n"]
    assert fake.closed is True
    assert "Stopped." in capsys.readouterr().out


def test_main_serial_exception(monkeypatch, capsys):
    def fail(**kwargs):
        raise simulator.serial.SerialException("порт недоступен")

    monkeypatch.setattr("sys.argv", ["simulator.py", "COM3"])
    monkeypatch.setattr(simulator.serial, "Serial", fail)

    simulator.main()

    assert "Couldn't open COM3: порт недоступен" in capsys.readouterr().out
