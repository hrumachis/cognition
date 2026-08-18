"""Minimal memory predictor.

v0 only memorizes expanded-term hash → outcome. First sighting is
not an error; a later mismatch is. This is a host table, not a
learned model. It exists so prediction error is a measurable
quantity from the first tick.
"""

from __future__ import annotations

from collections import OrderedDict

from core.term import Term
from storage.objects import content_hash


class Predictor:
    def __init__(self, capacity: int = 4096) -> None:
        self.capacity = capacity
        self.memory: OrderedDict[str, str] = OrderedDict()
        self.attempts = 0
        self.correct = 0
        self.unknown = 0

    def key_for(self, expanded: Term) -> str:
        return content_hash(expanded)

    def predict(self, expanded: Term) -> str | None:
        key = self.key_for(expanded)
        value = self.memory.get(key)
        if value is None:
            self.unknown += 1
            return None
        # Refresh LRU position.
        self.memory.move_to_end(key)
        return value

    def observe(self, expanded: Term, outcome: str) -> str:
        """Record outcome. Returns 'hit', 'miss', or 'new'."""
        key = self.key_for(expanded)
        previous = self.memory.get(key)
        self._store(key, outcome)
        if previous is None:
            return "new"
        self.attempts += 1
        if previous == outcome:
            self.correct += 1
            return "hit"
        return "miss"

    def score(self) -> float:
        if self.attempts == 0:
            return 0.0
        return self.correct / self.attempts

    def _store(self, key: str, value: str) -> None:
        if key in self.memory:
            self.memory.move_to_end(key)
            self.memory[key] = value
            return
        self.memory[key] = value
        if len(self.memory) > self.capacity:
            self.memory.popitem(last=False)

    def to_obj(self) -> dict:
        return {
            "capacity": self.capacity,
            "attempts": self.attempts,
            "correct": self.correct,
            "unknown": self.unknown,
            "memory": list(self.memory.items()),
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Predictor":
        pred = cls(capacity=int(obj.get("capacity", 4096)))
        pred.attempts = int(obj.get("attempts", 0))
        pred.correct = int(obj.get("correct", 0))
        pred.unknown = int(obj.get("unknown", 0))
        for key, value in obj.get("memory", []):
            pred.memory[str(key)] = str(value)
        return pred
