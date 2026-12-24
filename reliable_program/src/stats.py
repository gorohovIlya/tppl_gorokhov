from threading import Lock


class Stats:
    def __init__(self):
        self.received = 0
        self.valid = 0
        self.saved = 0
        self._lock = Lock()

    def inc_received(self):
        with self._lock:
            self.received += 1

    def inc_valid(self):
        with self._lock:
            self.valid += 1

    def inc_saved(self):
        with self._lock:
            self.saved += 1
