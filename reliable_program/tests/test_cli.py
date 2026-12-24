import csv
import re
import sys
import threading
from queue import Empty, Queue
from threading import Event, Thread
from types import SimpleNamespace

import pytest
from conftest import (
    ACC_PORT,
    TEMP_PORT,
    make_acc_packet,
    make_temp_packet,
    scripted_handler,
    wait_until,
)

import src.cli as cli
from src.request import Request
from src.stats import Stats


def test_package_reexports_cli_and_request():
    import src.reliable_program as package

    assert package.main is cli.main
    assert package.Request is Request
    assert package.save_queue_to_csv is cli.save_queue_to_csv


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def make_ready_callback(event: Event, limit: int):
    counter = {"value": 0}
    lock = threading.Lock()

    def callback():
        with lock:
            counter["value"] += 1
            if counter["value"] >= limit:
                event.set()

    return callback


def test_save_queue_to_csv_writes_header_and_dedupes(tmp_path):
    q = Queue()
    for row in [(1, 20.5, 1000), (2, 19.0, 1002), (1, 20.5, 1000), (3, 18.0, 999)]:
        q.put(row)
    stop_event = Event()
    stop_event.set()
    stats = Stats()
    path = tmp_path / "temp_pressure.csv"

    cli.save_queue_to_csv(
        str(path), ["timestamp_us", "temperature", "pressure"], q, stop_event, stats
    )

    assert q.empty()
    assert read_csv(path) == [
        ["timestamp_us", "temperature", "pressure"],
        ["1", "20.5", "1000"],
        ["2", "19.0", "1002"],
        ["3", "18.0", "999"],
    ]
    assert stats.saved == 3


def test_save_queue_to_csv_empty_queue_writes_only_header(tmp_path):
    path = tmp_path / "accel.csv"
    stop_event = Event()
    stop_event.set()
    stats = Stats()

    cli.save_queue_to_csv(
        str(path), ["timestamp_us", "x", "y", "z"], Queue(), stop_event, stats
    )

    assert read_csv(path) == [["timestamp_us", "x", "y", "z"]]
    assert stats.saved == 0


def test_save_queue_to_csv_drains_after_stop(tmp_path):
    q, stop_event, stats = Queue(), Event(), Stats()
    path = tmp_path / "accel.csv"
    thread = Thread(
        target=cli.save_queue_to_csv,
        args=(str(path), ["timestamp_us", "x", "y", "z"], q, stop_event, stats),
        daemon=True,
    )
    thread.start()
    try:
        q.put((1, 1, 2, 3))
        assert wait_until(lambda: stats.saved == 1)
        q.put((2, 4, 5, 6))
        stop_event.set()
        thread.join(timeout=3.0)
        assert not thread.is_alive()
    finally:
        stop_event.set()
        thread.join(timeout=3.0)

    assert read_csv(path) == [
        ["timestamp_us", "x", "y", "z"],
        ["1", "1", "2", "3"],
        ["2", "4", "5", "6"],
    ]
    assert stats.saved == 2


def test_save_queue_to_csv_retries_on_queue_timeout(tmp_path):
    class TimeoutOnceQueue(Queue):
        def __init__(self, rows):
            super().__init__()
            for row in rows:
                self.put(row)
            self.timeouts = 0

        def get(self, block=True, timeout=None):
            if self.timeouts == 0:
                self.timeouts += 1
                raise Empty
            return super().get(block=block, timeout=timeout)

    q = TimeoutOnceQueue([(1, 10, 20, 30)])
    stop_event = Event()
    stop_event.set()
    stats = Stats()
    path = tmp_path / "accel.csv"

    cli.save_queue_to_csv(
        str(path), ["timestamp_us", "x", "y", "z"], q, stop_event, stats
    )

    assert q.timeouts == 1
    assert read_csv(path) == [
        ["timestamp_us", "x", "y", "z"],
        ["1", "10", "20", "30"],
    ]
    assert stats.saved == 1


def test_save_queue_to_csv_flushes_every_50_rows(tmp_path, monkeypatch):
    class FlushTrackingFile:
        def __init__(self, file):
            self._file = file
            self.flushes = 0

        def flush(self):
            self.flushes += 1
            return self._file.flush()

        def __enter__(self):
            self._file.__enter__()
            return self

        def __exit__(self, *args):
            return self._file.__exit__(*args)

        def __getattr__(self, name):
            return getattr(self._file, name)

    tracked = []
    real_open = open

    def tracking_open(*args, **kwargs):
        file = FlushTrackingFile(real_open(*args, **kwargs))
        tracked.append(file)
        return file

    monkeypatch.setattr(cli, "open", tracking_open, raising=False)
    q = Queue()
    for i in range(100):
        q.put((i, 20.0, 1000 + i))
    stop_event = Event()
    stop_event.set()
    stats = Stats()

    cli.save_queue_to_csv(
        str(tmp_path / "temp_pressure.csv"),
        ["timestamp_us", "temperature", "pressure"],
        q,
        stop_event,
        stats,
    )

    # flush после заголовка, на 50-й и 100-й строке и при закрытии
    assert tracked[0].flushes == 4
    assert stats.saved == 100
    assert len(read_csv(tmp_path / "temp_pressure.csv")) == 101


def test_main_handles_keyboard_interrupt(
    redirect_sensor_ports, monkeypatch, tmp_path, capsys
):
    redirect_sensor_ports["blocked_hosts"].update({"95.163.237.76", "84.237.21.36"})
    monkeypatch.setattr(
        cli,
        "time",
        SimpleNamespace(sleep=lambda _: (_ for _ in ()).throw(KeyboardInterrupt())),
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["main.py", "--duration", "60"])

    cli.main()

    out = capsys.readouterr().out
    assert "server1: received=0, valid=0, saved=0" in out
    assert "server2: received=0, valid=0, saved=0" in out
    assert read_csv(tmp_path / "temp_pressure.csv") == [
        ["timestamp_us", "temperature", "pressure"]
    ]
    assert read_csv(tmp_path / "accel.csv") == [["timestamp_us", "x", "y", "z"]]


def test_main_collects_and_deduplicates_from_both_sensors(
    make_sensor_server, redirect_sensor_ports, monkeypatch, tmp_path, capsys
):
    temp_ready, acc_ready = Event(), Event()
    expected_temp = [
        (1_000_000, 20.5, 1013),
        (2_000_000, 19.25, 1005),
        (3_000_000, 18.0, 999),
    ]
    expected_acc = [
        (1_000_000, 1, -2, 3),
        (2_000_000, -4, 5, -6),
        (3_000_000, 7, 8, 9),
    ]
    temp_packets = [make_temp_packet(*row) for row in expected_temp]
    acc_packets = [make_acc_packet(*row) for row in expected_acc]
    temp_server = make_sensor_server(
        scripted_handler(
            temp_packets,
            shared=True,
            repeat=True,
            on_packet=make_ready_callback(temp_ready, 6),
        )
    )
    acc_server = make_sensor_server(
        scripted_handler(
            acc_packets,
            shared=True,
            repeat=True,
            on_packet=make_ready_callback(acc_ready, 6),
        )
    )

    redirect_sensor_ports["routes"][TEMP_PORT] = temp_server.port
    redirect_sensor_ports["routes"][ACC_PORT] = acc_server.port
    monkeypatch.setattr(
        cli,
        "time",
        SimpleNamespace(sleep=lambda _: temp_ready.wait(5.0) and acc_ready.wait(5.0)),
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["main.py", "--duration", "1"])

    cli.main()

    out = capsys.readouterr().out
    stats = {}
    for server_name in ("server1", "server2"):
        match = re.search(
            rf"{server_name}: received=(\d+), valid=(\d+), saved=(\d+)", out
        )
        assert match is not None, out
        stats[server_name] = tuple(map(int, match.groups()))

    temp_rows = read_csv(tmp_path / "temp_pressure.csv")
    acc_rows = read_csv(tmp_path / "accel.csv")
    assert temp_rows[0] == ["timestamp_us", "temperature", "pressure"]
    assert acc_rows[0] == ["timestamp_us", "x", "y", "z"]
    assert len(set(map(tuple, temp_rows[1:]))) == len(expected_temp)
    assert len(set(map(tuple, acc_rows[1:]))) == len(expected_acc)
    assert set(map(tuple, temp_rows[1:])) <= {
        tuple(str(value) for value in row) for row in expected_temp
    }
    assert set(map(tuple, acc_rows[1:])) <= {
        tuple(str(value) for value in row) for row in expected_acc
    }

    for name, rows in (("server1", temp_rows), ("server2", acc_rows)):
        received, valid, saved = stats[name]
        assert received >= valid >= saved == len(rows) - 1
        assert saved > 0
        assert valid > saved
