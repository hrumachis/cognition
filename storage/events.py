"""Append-only JSONL event log."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator


class EventLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = self.path.open("a", encoding="utf-8")
        self.count = _count_lines(self.path)

    def append(self, kind: str, tick: int, **payload: Any) -> dict:
        event = {"kind": kind, "tick": tick, **payload}
        self._fh.write(json.dumps(event, separators=(",", ":"), sort_keys=True))
        self._fh.write("\n")
        self.count += 1
        return event

    def flush(self) -> None:
        self._fh.flush()

    def close(self) -> None:
        self._fh.flush()
        self._fh.close()

    def iter_events(self) -> Iterator[dict]:
        self._fh.flush()
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    yield json.loads(line)


def _count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    n = 0
    with path.open("r", encoding="utf-8") as fh:
        for _ in fh:
            n += 1
    return n
