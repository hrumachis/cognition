"""Process-based parallelism for isolated work.

The live tick is sequential. We only fan out jobs that do not share
mutable cognition: ablation arms, and independent exact_gain scores.

Windows uses spawn. Callers should skip a process pool when the
payload is small — shipping a library+archive can cost more than the
work. Threads would not help: this is GIL-bound Python.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor


def serial_forced() -> bool:
    return os.environ.get("COGNITION_SERIAL", "").strip().lower() in {"1", "true", "yes"}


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
    with ProcessPoolExecutor(max_workers=n) as pool:
        return list(pool.map(fn, batch))
