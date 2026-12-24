import socket
from queue import Queue
from threading import Event, Thread

import pytest
from conftest import (
    ACC_PORT,
    TEMP_PORT,
    make_acc_packet,
    make_temp_packet,
    scripted_handler,
    wait_until,
)

from src.request import Request
from src.stats import Stats

HOST = "95.163.237.76"


def run_request_until(req: Request, server, condition, timeout: float = 5.0):
    thread = Thread(target=req, daemon=True)
    thread.start()
    try:
        assert wait_until(condition, timeout=timeout), "условие не выполнено"
    finally:
        req.stop_event.set()
        server.close()
        thread.join(timeout=3.0)
        assert not thread.is_alive()


def test_temp_pressure_valid_packets(make_sensor_server, redirect_sensor_ports):
    packets = [
        make_temp_packet(1000000, 20.5, 1013),
        make_temp_packet(2000000, -1.25, 998),
    ]
    server = make_sensor_server(scripted_handler(packets))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request([HOST], TEMP_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: q.qsize() == 2)

    rows = [q.get_nowait() for _ in range(2)]
    assert rows == [
        (1_000_000, 20.5, 1013),
        (2_000_000, -1.25, 998),
    ]
    assert (stats.received, stats.valid, stats.saved) == (2, 2, 0)
    assert req.sock is None


def test_accel_valid_packets(make_sensor_server, redirect_sensor_ports):
    packets = [
        make_acc_packet(10, -10, 0, 2147483647),
        make_acc_packet(20, 1, -2, 3),
    ]
    server = make_sensor_server(scripted_handler(packets))
    redirect_sensor_ports["routes"][ACC_PORT] = server.port
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request([HOST], ACC_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: q.qsize() == 2)

    assert [q.get_nowait() for _ in range(2)] == [
        (10, -10, 0, 2_147_483_647),
        (20, 1, -2, 3),
    ]
    assert (stats.received, stats.valid) == (2, 2)


def test_recv_exact_reassembles_fragmented_packet(
    make_sensor_server, redirect_sensor_ports
):
    packet = make_temp_packet(42, 18.75, 1005)
    server = make_sensor_server(scripted_handler([packet], chunk_size=2))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request([HOST], TEMP_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: q.qsize() == 1)

    assert q.get_nowait() == (42, 18.75, 1005)
    assert (stats.received, stats.valid) == (1, 1)


def test_bad_checksum_is_rejected(make_sensor_server, redirect_sensor_ports):
    packet = make_temp_packet(100, 20.0, 1000, bad_checksum=True)
    server = make_sensor_server(scripted_handler([packet]))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request([HOST], TEMP_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: stats.received >= 1)

    assert stats.received == 1
    assert stats.valid == 0
    assert q.empty()


def test_reconnects_after_checksum_error(make_sensor_server, redirect_sensor_ports):
    bad = make_acc_packet(100, 1, 2, 3, bad_checksum=True)
    good = make_acc_packet(200, 4, 5, 6)
    server = make_sensor_server(scripted_handler([bad, good], shared=True))
    redirect_sensor_ports["routes"][ACC_PORT] = server.port
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request([HOST], ACC_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: q.qsize() == 1)

    assert q.get_nowait() == (200, 4, 5, 6)
    assert (stats.received, stats.valid) == (2, 1)
    assert server.connections >= 2


def test_denied_handshake_raises_connection_error(
    make_sensor_server, redirect_sensor_ports
):
    server = make_sensor_server(scripted_handler([], grant=False))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    req = Request([HOST], TEMP_PORT, Queue(), Event(), Stats())

    with pytest.raises(ConnectionError):
        req._connect()
    assert req.sock is None


def test_failover_to_second_host(make_sensor_server, redirect_sensor_ports):
    packet = make_temp_packet(7, 21.5, 1001)
    server = make_sensor_server(scripted_handler([packet]))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    redirect_sensor_ports["blocked_hosts"].add("unreachable-host")
    q, stats, stop_event = Queue(), Stats(), Event()
    req = Request(["unreachable-host", HOST], TEMP_PORT, q, stop_event, stats)

    run_request_until(req, server, lambda: q.qsize() == 1)

    assert redirect_sensor_ports["attempted"][0] == ("unreachable-host", TEMP_PORT)
    assert redirect_sensor_ports["attempted"][1] == (HOST, TEMP_PORT)
    assert q.get_nowait() == (7, 21.5, 1001)
    assert (stats.received, stats.valid) == (1, 1)


def test_recv_exact_without_socket_raises():
    req = Request([HOST], TEMP_PORT, Queue(), Event(), Stats())

    with pytest.raises(ConnectionError, match="Сокет не инициализирован"):
        req._recv_exact(15)


def test_recv_exact_on_closed_connection_raises(make_sensor_server):
    server = make_sensor_server(lambda client, _port: None)
    client_sock = socket.create_connection(("127.0.0.1", server.port), timeout=2.0)
    req = Request([HOST], TEMP_PORT, Queue(), Event(), Stats())
    req.sock = client_sock

    try:
        assert wait_until(lambda: server.connections >= 1)
        assert wait_until(lambda: server.active_clients == 0)
        with pytest.raises(ConnectionError, match="Соединение закрыто сервером"):
            req._recv_exact(15)
    finally:
        client_sock.close()
        server.close()


def test_close_ignores_oserror():
    class FailingSocket:
        def close(self):
            raise OSError("close failed")

    req = Request([HOST], TEMP_PORT, Queue(), Event(), Stats())
    req.sock = FailingSocket()

    req._close()

    assert req.sock is None


def test_stop_event_prevents_connection(make_sensor_server, redirect_sensor_ports):
    server = make_sensor_server(scripted_handler([make_temp_packet(1, 1.0, 1)]))
    redirect_sensor_ports["routes"][TEMP_PORT] = server.port
    stop_event = Event()
    stop_event.set()
    q, stats = Queue(), Stats()
    req = Request([HOST], TEMP_PORT, q, stop_event, stats)

    req()

    assert server.connections == 0
    assert q.empty()
    assert (stats.received, stats.valid) == (0, 0)
