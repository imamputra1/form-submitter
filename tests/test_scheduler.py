# tests/test_scheduler.py
from __future__ import annotations

import time
from datetime import datetime, timedelta

from core.scheduler import ConcurrencyScheduler


class TestConcurrencyScheduler:
    def test_single_task_execution(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=1, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            return True

        results = scheduler.run(task, count=1)
        assert results == [True]
        assert scheduler.get_success_rate() == 100.0

    def test_multiple_tasks_parallel(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=4, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            return seed >= 0

        results = scheduler.run(task, count=8)
        assert len(results) == 8
        assert all(results)

    def test_jitter_delay_applied(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=1, delay_min=0.1, delay_max=0.2)

        def task(seed: int) -> bool:
            return True

        start = time.time()
        scheduler.run(task, count=2)
        elapsed = time.time() - start
        assert elapsed >= 0.2

    def test_start_time_blocking(self) -> None:
        future = datetime.now() + timedelta(seconds=0.3)
        scheduler = ConcurrencyScheduler(
            max_workers=1, delay_min=0.0, delay_max=0.0, start_time=future
        )

        def task(seed: int) -> bool:
            return True

        start = time.time()
        scheduler.run(task, count=1)
        elapsed = time.time() - start
        assert elapsed >= 0.25

    def test_seed_uniqueness(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=4, delay_min=0.0, delay_max=0.0)
        seeds: list[int] = []

        def task(seed: int) -> bool:
            seeds.append(seed)
            return True

        scheduler.run(task, count=20)
        assert len(seeds) == len(set(seeds))

    def test_failure_handling(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=1, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            if seed == 1:
                raise RuntimeError("boom")
            return True

        results = scheduler.run(task, count=3)
        assert results == [True, False, True]

    def test_success_rate_calculation(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=1, delay_min=0.0, delay_max=0.0)

        def task(seed: int) -> bool:
            return seed % 2 == 0

        scheduler.run(task, count=10)
        assert scheduler.get_success_rate() == 50.0

    def test_thread_safety_counter(self) -> None:
        scheduler = ConcurrencyScheduler(max_workers=8, delay_min=0.0, delay_max=0.0)
        counter = 0

        def task(seed: int) -> bool:
            nonlocal counter
            counter += 1
            return True

        scheduler.run(task, count=50)
        assert counter == 50
