from types import SimpleNamespace

import pytest
import serial

import main
from conftest import FakeSerial, write_script


def test_led_state_defaults():
    led = main.LedState()

    assert led.is_on is False
    assert led.color == "#000000"
    assert led.brightness == 100
    assert led.to_hex_with_brightness() == "000000"


def test_led_state_with_zero_brightness():
    led = main.LedState()
    led.is_on = True
    led.color = "#FF8040"
    led.brightness = 0

    assert led.to_hex_with_brightness() == "000000"


@pytest.mark.parametrize(
    ("brightness", "expected"),
    [(50, "804020"), (100, "FF8040"), (1, "030101")],
)
def test_led_state_scaling(brightness, expected):
    led = main.LedState()
    led.is_on = True
    led.color = "#FF8040"
    led.brightness = brightness

    assert led.to_hex_with_brightness() == expected


def test_simulation_backend():
    backend = main.SimulationBackend()
    backend.init_leds(2)

    assert backend.trace == [
        "0ms: LED 0 off, color #000000, brightness 100%",
        "0ms: LED 1 off, color #000000, brightness 100%",
    ]

    backend.leds[1].is_on = True
    backend.leds[1].color = "#00FF00"
    backend.apply_changes([1])
    backend.wait(500)
    backend.apply_changes([0, 1])

    assert backend.current_time_ms == 500
    assert backend.trace[2:] == [
        "0ms: LED 1 on, color #00FF00, brightness 100%",
        "500ms: LED 0 off, color #000000, brightness 100%",
        "500ms: LED 1 on, color #00FF00, brightness 100%",
    ]


def patch_serial(monkeypatch, fake: FakeSerial):
    def constructor(**kwargs):
        fake.port = kwargs.get("port")
        fake.baudrate = kwargs.get("baudrate")
        return fake

    monkeypatch.setattr(main.serial, "Serial", constructor)
    monkeypatch.setattr(main.time, "sleep", lambda seconds: None)


@pytest.fixture
def fake_serial(monkeypatch):
    def factory(responses):
        fake = FakeSerial(responses)
        patch_serial(monkeypatch, fake)
        return fake

    return factory


def test_serial_backend_ready(fake_serial):
    fake = fake_serial(["READY"])
    backend = main.SerialBackend("/dev/pts/3", baudrate=9600)

    assert fake.port == "/dev/pts/3"
    assert fake.baudrate == 9600
    assert fake.is_open


def test_serial_backend_empty_ready_line(fake_serial):
    fake_serial([""])
    backend = main.SerialBackend("COM3")

    assert backend.ser.is_open


def test_serial_backend_unexpected_ready(fake_serial):
    fake = fake_serial(["HELLO"])

    with pytest.raises(RuntimeError, match="Ожидался READY"):
        main.SerialBackend("COM3")

    assert fake.is_open is False


def test_serial_backend_init_and_frame(fake_serial):
    fake = fake_serial(["READY", "OK", "OK"])
    backend = main.SerialBackend("COM3")
    backend.init_leds(2)

    assert fake.written == [b"F" + b"000000" * 8 + b"\n"]

    backend.leds[0].is_on = True
    backend.leds[0].color = "#FF0000"
    backend.leds[0].brightness = 50
    backend.apply_changes([0])

    assert fake.written[1] == b"F" + b"800000" + b"000000" * 7 + b"\n"


def test_serial_backend_too_many_leds(fake_serial):
    fake = fake_serial(["READY"])
    backend = main.SerialBackend("COM3")

    with pytest.raises(RuntimeError, match="максимум 8 светодиодов"):
        backend.init_leds(9)

    assert fake.written == []


def test_serial_backend_frame_error(fake_serial):
    fake = fake_serial(["READY", "ERR"])
    backend = main.SerialBackend("COM3")

    with pytest.raises(RuntimeError, match="Ошибка отправки кадра"):
        backend.init_leds(1)

    assert fake.written == [b"F" + b"000000" * 8 + b"\n"]


def test_serial_backend_wait(fake_serial, monkeypatch):
    fake_serial(["READY"])
    backend = main.SerialBackend("COM3")
    sleeps = []
    monkeypatch.setattr(main.time, "sleep", sleeps.append)

    backend.wait(1500)

    assert sleeps == [1.5]


def test_serial_backend_close(fake_serial):
    fake_serial(["READY"])
    backend = main.SerialBackend("COM3")

    backend.close()
    backend.close()

    assert backend.ser.is_open is False


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (
            ["main.py", "script.glow"],
            SimpleNamespace(script="script.glow", port=None, baudrate=115200),
        ),
        (
            ["main.py", "script.glow", "-p", "/dev/pts/3", "-b", "9600"],
            SimpleNamespace(script="script.glow", port="/dev/pts/3", baudrate=9600),
        ),
    ],
)
def test_parse_args(monkeypatch, argv, expected):
    monkeypatch.setattr("sys.argv", argv)

    result = main.parse_args()

    assert vars(result) == vars(expected)


def test_main_simulation(tmp_path, monkeypatch, capsys):
    script = write_script(tmp_path, "leds 1; on 0; wait 2s;")
    monkeypatch.setattr(
        main, "parse_args", lambda: SimpleNamespace(script=str(script), port=None, baudrate=115200)
    )

    main.main()

    output = capsys.readouterr().out
    assert "0ms: LED 0 on" in output
    assert "Время завершения программы 2000 ms." in output


def test_main_file_error(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        main,
        "parse_args",
        lambda: SimpleNamespace(script=str(tmp_path / "missing.glow"), port=None, baudrate=115200),
    )

    with pytest.raises(SystemExit) as exc:
        main.main()

    assert exc.value.code == 1
    assert "Ошибка чтения файла" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("code", "error"),
    [
        ("leds 1; foo;", "Ошибка в скрипте"),
        ("leds 1; on;", "Ошибка в скрипте"),
        ("leds 1; on 5;", "Ошибка в скрипте"),
    ],
)
def test_main_script_errors(tmp_path, monkeypatch, capsys, code, error):
    script = write_script(tmp_path, code)
    monkeypatch.setattr(
        main, "parse_args", lambda: SimpleNamespace(script=str(script), port=None, baudrate=115200)
    )

    with pytest.raises(SystemExit) as exc:
        main.main()

    assert exc.value.code == 1
    assert error in capsys.readouterr().err


def test_main_serial(tmp_path, monkeypatch, capsys):
    script = write_script(tmp_path, "leds 1; on 0;")
    fake = FakeSerial(["READY", "OK", "OK"])
    patch_serial(monkeypatch, fake)
    monkeypatch.setattr(
        main,
        "parse_args",
        lambda: SimpleNamespace(script=str(script), port="COM3", baudrate=115200),
    )

    main.main()

    frame = b"F" + b"000000" * 8 + b"\n"
    assert fake.written == [frame, frame]
    assert fake.is_open is False
    assert "ms:" not in capsys.readouterr().out


def test_main_serial_exception(tmp_path, monkeypatch, capsys):
    script = write_script(tmp_path, "leds 1;")

    def fail(**kwargs):
        raise serial.SerialException("нет такого порта")

    monkeypatch.setattr(main.serial, "Serial", fail)
    monkeypatch.setattr(
        main,
        "parse_args",
        lambda: SimpleNamespace(script=str(script), port="COM3", baudrate=115200),
    )

    with pytest.raises(SystemExit) as exc:
        main.main()

    assert exc.value.code == 1
    assert "Ошибка связи с устройством" in capsys.readouterr().err


def test_main_serial_runtime_error(tmp_path, monkeypatch, capsys):
    script = write_script(tmp_path, "leds 9;")
    fake = FakeSerial(["READY"])
    patch_serial(monkeypatch, fake)
    monkeypatch.setattr(
        main,
        "parse_args",
        lambda: SimpleNamespace(script=str(script), port="COM3", baudrate=115200),
    )

    with pytest.raises(SystemExit) as exc:
        main.main()

    assert exc.value.code == 1
    assert "Ошибка связи с устройством" in capsys.readouterr().err
    assert fake.is_open is False
