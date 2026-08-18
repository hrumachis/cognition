"""Process-based parallelism for isolated work.

The live tick is sequential. Process pools are only for isolated jobs
such as ablation arms.

Windows uses spawn. Callers should skip a process pool when the
payload is small — shipping a library+archive can cost more than the
work. Threads would not help: this is GIL-bound Python.
"""

from __future__ import annotations

import os
import signal
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor


def serial_forced() -> bool:
    return os.environ.get("COGNITION_SERIAL", "").strip().lower() in {"1", "true", "yes"}


def _ignore_sigint() -> None:
    """Children must not handle Ctrl+C; the parent checkpoints and exits."""
    try:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
    except (ValueError, OSError):
        pass


def cpu_count() -> int:
    return os.cpu_count() or 1


def worker_count(wanted: int) -> int:
    if serial_forced() or wanted <= 1:
        return 1
    return max(1, min(wanted, cpu_count()))


def map_ordered(fn: Callable, items: Sequence, *, workers: int | None = None) -> list:
    """Apply fn to each item. Result order matches input order."""
    batch = list(items)
    if not batch:
        return []
    n = worker_count(workers if workers is not None else len(batch))
    if n <= 1 or len(batch) == 1:
        return [fn(item) for item in batch]
    pool = ProcessPoolExecutor(max_workers=n, initializer=_ignore_sigint)
    try:
        result = list(pool.map(fn, batch))
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return result
