"""Storage interface. Persistence must not change cognition."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from cognition.state import CognitiveState
from core.limits import Limits
from storage.checkpoint import CheckpointStore


class StateStore(Protocol):
    def exists(self) -> bool: ...
    def load(self) -> CognitiveState: ...
    def persist_step(self, state: CognitiveState, limits: Limits | None = None) -> None: ...
    def save(self, state: CognitiveState, limits: Limits | None = None) -> None: ...


class JsonStateStore:
    """Legacy full-rewrite JSON store. Kept as a reference implementation."""

    def __init__(self, directory: Path) -> None:
        self._inner = CheckpointStore(directory)

    def exists(self) -> bool:
        return self._inner.exists()

    def load(self) -> CognitiveState:
        return self._inner.load()

    def persist_step(self, state: CognitiveState, limits: Limits | None = None) -> None:
        return None

    def save(self, state: CognitiveState, limits: Limits | None = None) -> None:
        self._inner.save(state, limits)
