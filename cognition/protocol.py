"""Frozen experiment-v1 protocol identifiers.

Methodology does not change during a confirmatory size-11 run.
"""

from __future__ import annotations

from pathlib import Path

PROTOCOL_VERSION = "experiment-v1"
# Tick that finishes the size-ordered {S,K} enumerator through size 11.
SIZE11_TICK = 3238
EVAL_POINTS = (500, 1000, 2000, SIZE11_TICK)


def source_commit() -> str:
    """Short SHA from .git without spawning a process."""
    try:
        here = Path(__file__).resolve()
        root = here.parents[1]
        head = (root / ".git" / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref:"):
            ref = head.split(" ", 1)[1].strip()
            sha = (root / ".git" / ref).read_text(encoding="utf-8").strip()
        else:
            sha = head
        return sha[:7] if sha else ""
    except OSError:
        return ""
