import socket
import struct
import threading
import time
from collections.abc import Callable

import pytest

TEMP_PORT = 5123
ACC_PORT = 5124


def make_temp_packet(
    timestamp: int, temperature: float, pressure: int, *, bad_checksum: bool = False
) -> bytes:
    body = struct.pack(">Qfh", timestamp, temperature, pressure)
    checksum = (sum(body) % 256) ^ (0xFF if bad_checksum else 0)
    return body + bytes([checksum])


def make_acc_packet(
    timestamp: int, x: int, y: int, z: int, *, bad_checksum: bool = False
) -> bytes:
    body = struct.pack(">Qiii", timestamp, x, y, z)
    checksum = (sum(body) % 256) ^ (0xFF if bad_checksum else 0)
    return body + bytes([checksum])


def wait_until(
    predicate: Callable[[], bool], timeout: float = 5.0, interval: float = 0.01
) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return False


def recv_exact(sock: socket.socket, num_bytes: int) -> bytes:
    chunks = []
    received = 0
    while received < num_bytes:
        chunk = sock.recv(num_bytes - received)
        if not chunk:
            raise ConnectionError("Соединение закрыто")
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks)


class FakeSensorServer:
    """Локальный TCP-сервер, имитирующий протокол датчиков."""

    def __init__(self, handler: Callable[[socket.socket, int], None]):
        self._handler = handler
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(16)
        self._sock.settimeout(0.05)
        self.port = self._sock.getsockname()[1]
        self.connections = 0
        self._stop = threading.Event()
        self._clients: list[socket.socket] = []
        self._clients_lock = threading.Lock()
        self._accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._accept_thread.start()

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                client, _ = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            with self._clients_lock:
                self._clients.append(client)
                self.connections += 1
            thread = threading.Thread(target=self._handle, args=(client,), daemon=True)
            thread.start()

    def _handle(self, client: socket.socket):
        try:
            self._handler(client, self.port)
        except (OSError, ConnectionError):
            pass
        finally:
            with self._clients_lock:
                if client in self._clients:
                    self._clients.remove(client)
            try:
                client.close()
            except OSError:
                pass

    @property
    def active_clients(self) -> int:
        with self._clients_lock:
            return len(self._clients)

    def close(self):
        self._stop.set()
        with self._clients_lock:
            clients = list(self._clients)
        for client in clients:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                client.close()
            except OSError:
                pass
        try:
            self._sock.close()
        except OSError:
            pass
        self._accept_thread.join(timeout=2.0)


def scripted_handler(
    packets: list[bytes],
    *,
    grant: bool = True,
    chunk_size: int | None = None,
    shared: bool = False,
    repeat: bool = False,
    on_packet: Callable[[], None] | None = None,
) -> Callable[[socket.socket, int], None]:
    """Отдаёт скриптованные пакеты по команде get, затем держит соединение открытым.

    При shared=True порядок пакетов сохраняется между переподключениями.
    """

    shared_state = {"index": 0}
    state_lock = threading.Lock()

    def handler(client: socket.socket, _port: int):
        client.settimeout(3.0)
        if recv_exact(client, len(b"isu_pt")) != b"isu_pt":
            return
        if grant:
            client.sendall(b"granted")
        else:
            client.sendall(b"denied")
            return

        connection_index = 0
        while True:
            if recv_exact(client, len(b"get")) != b"get":
                return
            with state_lock:
                if shared:
                    index = shared_state["index"]
                    shared_state["index"] += 1
                else:
                    index = connection_index
                    connection_index += 1
                if repeat and packets:
                    index %= len(packets)
            if index >= len(packets):
                # Ждём закрытия со стороны сервера/клиента, не отдавая новых данных.
                client.settimeout(None)
                try:
                    while client.recv(1024):
                        pass
                except OSError:
                    pass
                return
            packet = packets[index]
            if on_packet is not None:
                on_packet()
            if chunk_size is None:
                client.sendall(packet)
            else:
                for offset in range(0, len(packet), chunk_size):
                    client.sendall(packet[offset : offset + chunk_size])
                    time.sleep(0.005)

    return handler


@pytest.fixture
def redirect_sensor_ports(monkeypatch):
    """Перенаправляет подключения к портам датчиков на локальные тестовые серверы."""
    routes: dict[int, int] = {}
    blocked_hosts: set[str] = set()
    attempted: list[tuple[str, int]] = []
    real_create_connection = socket.create_connection

    def fake_create_connection(address, timeout=None, source_address=None):
        host, port = address
        attempted.append((host, port))
        if host in blocked_hosts:
            raise OSError(f"Host unreachable: {host}")
        if port in routes:
            address = ("127.0.0.1", routes[port])
        return real_create_connection(address, timeout, source_address)

    monkeypatch.setattr(socket, "create_connection", fake_create_connection)
    return {"routes": routes, "blocked_hosts": blocked_hosts, "attempted": attempted}


@pytest.fixture
def make_sensor_server():
    servers: list[FakeSensorServer] = []

    def factory(handler: Callable[[socket.socket, int], None]) -> FakeSensorServer:
        server = FakeSensorServer(handler)
        servers.append(server)
        return server

    yield factory
    for server in servers:
        server.close()
