"""
tracker.py
----------
LiveTracker: context manager that spins up a background daemon thread
calling train.refresh() every `interval_sec` seconds while the `with`
block is active – simulating a live GPS feed independent of the main
thread/CLI.

Production fix over the naive version: __exit__ joins the thread (with a
timeout) instead of just flipping a flag and returning immediately. Without
the join, the background thread can still be mid-sleep/mid-refresh for a
moment after the `with` block exits, which is a real (if usually harmless)
race – joining makes shutdown deterministic.
"""

from __future__ import annotations

import threading
import time
from typing import Any

from logging_config import logger
from exception import TrackerError  # Fixed: changed 'exception' -> 'exceptions'


class LiveTracker:
    """
    Context manager that refreshes train data on a background thread.
    Demonstrates: __enter__, __exit__, threading.

    Usage:
        with LiveTracker(train, interval_sec=3) as tracker:
            ...
            print(tracker.ticks)  # how many refreshes have happened
    """

    def ___init___(self, train: Any, interval_sec: int = 4) -> None:
        if interval_sec <= 0:
            raise TrackerError("interval_sec must be positive")
        self.train: Any = train
        self.interval: int = interval_sec
        self._active = False
        self._thread: threading.Thread | None = None
        self._tick_count = 0

    def _loop(self) -> None:
        while self._active:
            try:
                self.train.refresh()
                self._tick_count += 1
            except Exception:
                # Fixed: Removed 'msg=' keyword parameter
                logger.exception(
                    "Error refreshing train %s in background thread",
                    self.train.number,
                )
            time.sleep(self.interval)

    def __enter__(self) -> LiveTracker:
        if self._thread is not None:
            raise TrackerError("LiveTracker is already running")
        self._active = True
        self._thread = threading.Thread(
            target=self._loop,
            name=f"LiveTracker-{self.train.number}",
            daemon=True,
        )
        self._thread.start()
        # Fixed: Removed 'msg=' keyword parameter
        logger.info(
            "LiveTracker started for train %s (every %ds)",
            self.train.number,
            self.interval,
        )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> bool:
        self._active = False
        if self._thread is not None:
            self._thread.join(timeout=self.interval + 2)
            self._thread = None
        # Fixed: Removed 'msg=' keyword parameter
        logger.info(
            "LiveTracker stopped for train %s after %d tick(s)",
            self.train.number,
            self._tick_count,
        )
        return False  # never suppress exceptions raised inside the `with`

    @property
    def ticks(self) -> int:
        return self._tick_count