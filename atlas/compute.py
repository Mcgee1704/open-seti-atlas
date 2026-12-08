"""Cooperative resource limits for local PyTorch jobs."""

import time
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass(frozen=True)
class ComputeBudget:
    threads: int = 2
    batch_size: int = 32
    duty_percent: int = 50

    @contextmanager
    def batch(self):
        started = time.monotonic()
        yield
        if self.duty_percent < 100:
            elapsed = time.monotonic() - started
            time.sleep(elapsed * (100 / self.duty_percent - 1))
