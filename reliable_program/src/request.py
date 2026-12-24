import socket
import struct
from queue import Queue
from threading import Event

from .stats import Stats


class Request:
    def __init__(
        self,
        hosts: list[str],
        port: int,
        q: Queue,
        stop_event: Event,
        stats: Stats,
    ):
        self.hosts = hosts
        self.port = int(port)
        self.q = q
        self.stop_event = stop_event
        self.stats = stats
        self.sock: socket.socket | None = None
        self.mapping = {
            5123: self._call_date_temp_press,
            5124: self._call_acc,
        }

    def _recv_exact(self, num_bytes: int) -> bytes:
        chunks = []
        received = 0
        while received < num_bytes:
            if self.sock is None:
                raise ConnectionError("Сокет не инициализирован")
            chunk = self.sock.recv(num_bytes - received)
            if not chunk:
                raise ConnectionError("Соединение закрыто сервером")
            chunks.append(chunk)
            received += len(chunk)
        return b"".join(chunks)

    def _connect(self):
        for host in self.hosts:
            try:
                sock = socket.create_connection((host, self.port), timeout=2.0)
                sock.settimeout(2.0)
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                sock.sendall(b"isu_pt")

                resp = sock.recv(1024)
                if resp != b"granted":
                    sock.close()
                    continue

                self.sock = sock
                return
            except OSError:
                continue
        raise ConnectionError(
            f"Не удалось подключиться ни к одному серверу на порт {self.port}"
        )

    def _close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None

    def _call_date_temp_press(self) -> None:
        while not self.stop_event.is_set():
            try:
                self._connect()
                while not self.stop_event.is_set():
                    if self.sock is None:
                        raise ConnectionError("Не задан сокет")
                    self.sock.sendall(b"get")
                    packet = self._recv_exact(15)
                    self.stats.inc_received()

                    if len(packet) != 15 or sum(packet[:-1]) % 256 != packet[-1]:
                        raise ValueError("Ошибка контрольной суммы или размера пакета")

                    self.stats.inc_valid()
                    ts, temp, press = struct.unpack(">Qfh", packet[:-1])
                    self.q.put((ts, temp, press))
            except Exception:
                self._close()
                self.stop_event.wait(0.2)
            finally:
                self._close()

    def _call_acc(self) -> None:
        while not self.stop_event.is_set():
            try:
                self._connect()
                while not self.stop_event.is_set():
                    if self.sock is None:
                        raise ConnectionError("Не задан сокет")
                    self.sock.sendall(b"get")
                    packet = self._recv_exact(21)
                    self.stats.inc_received()

                    if len(packet) != 21 or sum(packet[:-1]) % 256 != packet[-1]:
                        raise ValueError("Ошибка контрольной суммы или размера пакета")

                    self.stats.inc_valid()
                    ts, acc_x, acc_y, acc_z = struct.unpack(">Qiii", packet[:-1])
                    self.q.put((ts, acc_x, acc_y, acc_z))
            except Exception:
                self._close()
                self.stop_event.wait(0.2)
            finally:
                self._close()

    def __call__(self):
        return self.mapping[self.port]()
