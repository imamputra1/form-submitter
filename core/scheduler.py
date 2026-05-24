# core/scheduler.py
from __future__ import annotations

import logging
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Any, Callable

logger = logging.getLogger(__name__)


class ConcurrencyScheduler:
    """Thread-safe scheduler for parallel form submissions with jitter and time-awareness."""

    def __init__(
        self,
        max_workers: int = 4,
        delay_min: float = 0.5,
        delay_max: float = 2.0,
        start_time: datetime | None = None,
    ) -> None:
        self._max_workers = max_workers
        self._delay_min = delay_min
        self._delay_max = delay_max
        self._start_time = start_time
        self._lock = threading.Lock()
        self._results: list[bool] = []
        self._seed_counter = 0

    def _compute_jitter(self) -> float:
        """Calculate random delay within configured bounds."""
        return random.uniform(self._delay_min, self._delay_max)

    def _wait_until_start(self) -> None:
        """Block until configured start_time is reached."""
        if self._start_time is None:
            return
        now = datetime.now()
        if now < self._start_time:
            wait_seconds = (self._start_time - now).total_seconds()
            logger.info(f"Waiting {wait_seconds:.1f}s until start_time...")
            time.sleep(wait_seconds)

    def _next_seed(self) -> int:
        """Thread-safe seed generation to prevent race conditions."""
        with self._lock:
            seed = self._seed_counter
            self._seed_counter += 1
            return seed

    def _execute_single(
        self,
        task_fn: Callable[[int], bool],
        index: int,
    ) -> bool:
        """Execute one task with jitter delay and isolated seed."""
        self._wait_until_start()
        jitter = self._compute_jitter()
        time.sleep(jitter)

        seed = self._next_seed()
        logger.debug(f"Worker {index}: seed={seed}, jitter={jitter:.2f}s")

        try:
            result = task_fn(seed)
            with self._lock:
                self._results.append(result)
            return result
        except Exception as exc:
            logger.error(f"Worker {index} failed: {exc}")
            with self._lock:
                self._results.append(False)
            return False

    def run(
        self,
        task_fn: Callable[[int], bool],
        count: int,
    ) -> list[bool]:
        """Distribute count tasks across thread pool.

        Args:
            task_fn: Function accepting seed int, returning bool.
            count: Total number of submissions to execute.

        Returns:
            List of boolean results per task.
        """
        self._results = []
        logger.info(f"Scheduling {count} tasks across {self._max_workers} workers")

        with ThreadPoolExecutor(max_workers=self._max_workers) as executor:
            futures = {
                executor.submit(self._execute_single, task_fn, i): i
                for i in range(count)
            }

            for future in as_completed(futures):
                idx = futures[future]
                try:
                    future.result()
                except Exception as exc:
                    logger.error(f"Future {idx} unhandled exception: {exc}")

        return self._results

    def get_success_rate(self) -> float:
        """Calculate percentage of successful submissions."""
        if not self._results:
            return 0.0
        return sum(self._results) / len(self._results) * 100.0
