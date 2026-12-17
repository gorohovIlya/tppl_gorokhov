"""Общие фикстуры и вспомогательные классы для тестов."""

from pathlib import Path

import client
import main
import simulator

ROOT = Path(__file__).resolve().parents[1]


class FakeBackend:
    """Поддельный бэкенд: записывает все вызовы интерпретатора."""

    def __init__(self):
        self.leds: list[main.LedState] = []
        self.inited: list[int] = []
        self.applied: list[list[int]] = []
        self.waited: list[int] = []

    def init_leds(self, count: int):
        self.inited.append(count)
        self.leds = [main.LedState() for _ in range(count)]

    def apply_changes(self, changed_indices: list[int]):
        self.applied.append(list(changed_indices))

    def wait(self, duration_ms: int):
        self.waited.append(duration_ms)


class FakeSerial:
    """Поддельный serial.Serial с очередями ответов и записей."""

    def __init__(self, responses: list[str], port: str | None = None, baudrate: int | None = None):
        self.responses = list(responses)
        self.written: list[bytes] = []
        self.is_open = True
        self.port = port
        self.baudrate = baudrate

    def readline(self) -> bytes:
        if not self.responses:
            return b""
        return (self.responses.pop(0) + "\n").encode()

    def write(self, data: bytes):
        self.written.append(data)
        return len(data)

    def close(self):
        self.is_open = False


def write_script(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "script.glow"
    path.write_text(text, encoding="utf-8")
    return path


__all__ = [
    "ROOT",
    "FakeBackend",
    "FakeSerial",
    "client",
    "main",
    "simulator",
    "write_script",
]
