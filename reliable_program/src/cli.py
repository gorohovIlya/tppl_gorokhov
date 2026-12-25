import argparse
import csv
import logging
import math
import time
from queue import Empty, Queue
from threading import Event, Thread

from .request import Request, Stats


def setup_logging():
    logging.basicConfig(
        filename="log.txt",
        filemode="w",
        level=logging.ERROR,
        format="%(asctime)s %(message)s",
        encoding="utf-8",
    )


def validate_row(
    row: tuple,
    headers: list[str],
    bounds: list[tuple[float, float]] | None = None,
) -> str | None:
    values = row[1:]
    for i, val in enumerate(values):
        col_name = headers[i + 1] if i + 1 < len(headers) else f"col_{i}"

        if not math.isfinite(val):
            return f"неконечное число ({col_name}={val})"

        if bounds and i < len(bounds):
            min_v, max_v = bounds[i]
            if not (min_v <= val <= max_v):
                return (
                    f"выход за границы ({col_name}={val}, ожидается [{min_v}, {max_v}])"
                )

    return None


def save_queue_to_csv(
    filename: str,
    headers: list[str],
    q: Queue,
    stop_event: Event,
    stats: Stats,
    bounds: list[tuple[float, float]] | None = None,
):
    seen_records = set()
    with open(filename, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        f.flush()

        while not stop_event.is_set() or not q.empty():
            try:
                row = q.get(timeout=0.5)
                if row in seen_records:
                    continue
                seen_records.add(row)

                error_reason = validate_row(row, headers, bounds)
                if error_reason is not None:
                    logging.error(
                        "[%s] Отброшена запись %s: %s", filename, row, error_reason
                    )
                    continue

                writer.writerow(row)
                stats.inc_saved()

                if stats.saved % 50 == 0:
                    f.flush()
            except Empty:
                continue
        f.flush()


def main():
    setup_logging()
    parser = argparse.ArgumentParser(description="Сбор показаний с сетевых датчиков")
    parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="Время сбора в секундах (по умолчанию 60)",
    )
    args = parser.parse_args()
    print("Сбор данных...")
    hosts = ["95.163.237.76", "84.237.21.36"]
    port_temp, port_acc = 5123, 5124
    connections_per_server = 4

    q_1, q_2 = Queue(), Queue()
    stats_1, stats_2 = Stats(), Stats()
    stop_event = Event()

    writer_1 = Thread(
        target=save_queue_to_csv,
        args=(
            "temp_pressure.csv",
            ["timestamp_us", "temperature", "pressure"],
            q_1,
            stop_event,
            stats_1,
            [(-50.0, 100.0), (500, 1500)],
        ),
    )
    writer_2 = Thread(
        target=save_queue_to_csv,
        args=(
            "accel.csv",
            ["timestamp_us", "x", "y", "z"],
            q_2,
            stop_event,
            stats_2,
        ),
    )
    writer_1.start()
    writer_2.start()

    workers = []
    for _ in range(connections_per_server):
        t1 = Thread(target=Request(hosts, port_temp, q_1, stop_event, stats_1))
        t2 = Thread(target=Request(hosts, port_acc, q_2, stop_event, stats_2))
        t1.start()
        t2.start()
        workers.extend([t1, t2])

    try:
        time.sleep(args.duration)
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        for t in workers:
            t.join()
        writer_1.join()
        writer_2.join()

        print(
            f"server1: received={stats_1.received}, valid={stats_1.valid}, saved={stats_1.saved}"
        )
        print(
            f"server2: received={stats_2.received}, valid={stats_2.valid}, saved={stats_2.saved}"
        )
