from threading import Thread

from src.stats import Stats


def test_stats_start_at_zero():
    stats = Stats()
    assert (stats.received, stats.valid, stats.saved) == (0, 0, 0)


def test_stats_increments_are_independent():
    stats = Stats()
    stats.inc_received()
    stats.inc_received()
    stats.inc_valid()
    stats.inc_saved()
    stats.inc_saved()
    stats.inc_saved()

    assert (stats.received, stats.valid, stats.saved) == (2, 1, 3)


def test_stats_concurrent_increments():
    stats = Stats()
    threads_per_counter = 8
    increments = 500

    def increment(counter, count):
        for _ in range(count):
            counter()

    threads = []
    for counter in (stats.inc_received, stats.inc_valid, stats.inc_saved):
        for _ in range(threads_per_counter):
            thread = Thread(target=increment, args=(counter, increments))
            threads.append(thread)
            thread.start()
    for thread in threads:
        thread.join(timeout=5.0)
        assert not thread.is_alive()

    expected = threads_per_counter * increments
    assert (stats.received, stats.valid, stats.saved) == (expected, expected, expected)
