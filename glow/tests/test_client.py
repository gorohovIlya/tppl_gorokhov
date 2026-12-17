import pytest

import client
from conftest import FakeSerial


def test_send_frame(monkeypatch, capsys):
    fake = FakeSerial(["OK"])
    sleeps = []
    monkeypatch.setattr(client.time, "sleep", sleeps.append)

    client.send_frame(fake, "F" + "FF0000" * 8)

    assert fake.written == [("F" + "FF0000" * 8 + "\n").encode()]
    assert sleeps == [0.05]
    output = capsys.readouterr().out
    assert f"Send: F{'FF0000' * 8}\n" in output
    assert "Ответ    : OK\n" in output


def test_main_without_arguments(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["client.py"])
    client.main()

    output = capsys.readouterr().out
    assert "Usage: python arduino_emulator.py <порт>" in output
    assert "Example: python arduino_emulator.py /dev/pts/3" in output


def test_main_sends_all_frames(monkeypatch, capsys):
    fake = FakeSerial(["READY", "OK", "ERR", "ERR", "ERR", "ERR"])
    monkeypatch.setattr("sys.argv", ["client.py", "/dev/pts/3"])
    monkeypatch.setattr(client.serial, "Serial", lambda **kwargs: fake)
    monkeypatch.setattr(client.time, "sleep", lambda seconds: None)

    client.main()

    assert fake.written == [
        b"F" + b"FF0000" * 8 + b"\n",
        b"X" + b"FF0000" * 8 + b"\n",
        b"F" + b"FF0000" * 7 + b"\n",
        b"FZZ0000" + b"FF0000" * 7 + b"\n",
        b"F" + b"FF0000" * 9 + b"\n",
    ]
    assert fake.is_open is False
    output = capsys.readouterr().out
    assert "Open /dev/pts/3..." in output
    assert "Recieved: 'READY'" in output
    assert "Ответ    : ERR" in output


def test_main_serial_exception(monkeypatch, capsys):
    def fail(**kwargs):
        raise client.serial.SerialException("нет порта")

    monkeypatch.setattr("sys.argv", ["client.py", "COM3"])
    monkeypatch.setattr(client.serial, "Serial", fail)

    client.main()

    assert "Connection error: нет порта" in capsys.readouterr().out
