"""Cooperative resource limits for local PyTorch jobs."""

import fcntl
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


@contextmanager
def queue_operation(queue, task):
    """Keep simultaneous coordinator processes from repeating the same work."""
    if not (queue / "manifest.json").is_file():
        raise ValueError(f"No Atlas queue manifest in {queue}.")
    with (queue / f".atlas-{task}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(f"A {task} operation is already active for this queue.") from error
        yield
