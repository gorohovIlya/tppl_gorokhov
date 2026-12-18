import argparse
import sys
import time

import serial

from glow.errors import GlowRuntimeError, GlowSyntaxError, LexicalError
from glow.interpreter import Interpreter

HARDWARE_LED_COUNT = 8


class LedState:
    def __init__(self):
        self.is_on: bool = False
        self.color: str = "#000000"
        self.brightness: int = 100

    def to_hex_with_brightness(self) -> str:
        if not self.is_on or self.brightness <= 0:
            return "000000"
        hex_clean = self.color.lstrip("#")
        r = (int(hex_clean[0:2], 16) * self.brightness + 50) // 100
        g = (int(hex_clean[2:4], 16) * self.brightness + 50) // 100
        b = (int(hex_clean[4:6], 16) * self.brightness + 50) // 100
        return f"{r:02X}{g:02X}{b:02X}"


class SimulationBackend:
    def __init__(self):
        self.current_time_ms: int = 0
        self.trace: list[str] = []
        self.leds: list[LedState] = []

    def init_leds(self, count: int):
        self.leds = [LedState() for _ in range(count)]
        for i in range(count):
            self._record_led(i)

    def _record_led(self, index: int):
        led = self.leds[index]
        status = "on" if led.is_on else "off"
        self.trace.append(
            f"{self.current_time_ms}ms: LED {index} {status}, "
            f"color {led.color}, brightness {led.brightness}%"
        )

    def apply_changes(self, changed_indices: list[int]):
        for i in changed_indices:
            self._record_led(i)

    def wait(self, duration_ms: int):
        self.current_time_ms += duration_ms


class SerialBackend:
    def __init__(
        self, port: str, baudrate: int = 115200, led_limit: int = HARDWARE_LED_COUNT
    ):
        self.led_limit = led_limit
        self.ser = serial.Serial(port=port, baudrate=baudrate, timeout=2.5)
        ready = self.ser.readline().decode("utf-8").strip()
        if ready and ready != "READY":
            self.ser.close()
            raise RuntimeError(f"Ожидался READY от устройства, получено: {ready!r}")
        self.ser.timeout = 1.0
        self.leds: list[LedState] = []

    def init_leds(self, count: int):
        if count > self.led_limit:
            raise RuntimeError(
                f"Устройство поддерживает максимум {self.led_limit} светодиодов (запрошено: {count})"
            )
        self.leds = [LedState() for _ in range(count)]
        self._send_frame()

    def apply_changes(self, changed_indices: list[int]):
        self._send_frame()

    def _send_frame(self):
        active = "".join(led.to_hex_with_brightness() for led in self.leds)
        padding = "000000" * (self.led_limit - len(self.leds))
        self.ser.write(f"F{active}{padding}\n".encode("utf-8"))
        response = self.ser.readline().decode("utf-8").strip()
        if response == "READY":
            response = self.ser.readline().decode("utf-8").strip()
        if response != "OK":
            raise RuntimeError(f"Ошибка отправки кадра: {response!r}")

    def wait(self, duration_ms: int):
        time.sleep(duration_ms / 1000.0)

    def close(self):
        if self.ser.is_open:
            self.ser.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Интерпретатор DSL-языка Glow")
    parser.add_argument("script", help="Путь к файлу скрипта")
    parser.add_argument(
        "-p",
        "--port",
        help="Serial-порт (например, /dev/pts/3 или COM3). Если не указан, запускается симуляция.",
    )
    parser.add_argument(
        "-b",
        "--baudrate",
        type=int,
        default=115200,
        help="Скорость Serial-порта (по умолчанию 115200)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    try:
        with open(args.script, "r", encoding="utf-8") as f:
            code = f.read()
    except OSError as e:
        print(f"Ошибка чтения файла: {e}", file=sys.stderr)
        sys.exit(1)

    backend = None
    try:
        if args.port:
            backend = SerialBackend(port=args.port, baudrate=args.baudrate)
        else:
            backend = SimulationBackend()

        interpreter = Interpreter(backend)
        interpreter.eval(code)

        if isinstance(backend, SimulationBackend):
            for line in backend.trace:
                print(line)
            print(f"\nВремя завершения программы {backend.current_time_ms} ms.")

    except (LexicalError, GlowSyntaxError, GlowRuntimeError) as e:
        print(f"Ошибка в скрипте: {e}", file=sys.stderr)
        sys.exit(1)
    except (serial.SerialException, RuntimeError) as e:
        print(f"Ошибка связи с устройством: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if isinstance(backend, SerialBackend):
            backend.close()


if __name__ == "__main__":
    main()
