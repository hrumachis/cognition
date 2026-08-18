"""Structural spine predictor.

Not a lookup table from exact term hash to exact result hash. G0 never
repeats a term, so that table never generalizes.

This predictor records (head, arity) → majority behavior class from
observations. After seeing several K x y → x it can predict a never-
before-seen K (S S) (K K) as copy_arg_0 = (S S).

The K/S reduction rules are not hard-coded here. The mapping is
counted from observed outcomes.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from cognition.behavior import classify_outcome, peel_spine
from cognition.library import Library
from core.term import Atom, Term


class Predictor:
    def __init__(self) -> None:
        self.table: dict[str, Counter[str]] = defaultdict(Counter)
        self.attempts = 0
        self.exact_correct = 0
        self.class_correct = 0
        self.unknown = 0

    @property
    def correct(self) -> int:
        return self.exact_correct

    def spine_key(self, term: Term, library: Library | None = None) -> str:
        compressed = library.compress(term) if library is not None else term
        head, args = peel_spine(compressed)
        return f"{head}:{len(args)}"

    def predict(self, applied: Term, library: Library | None = None) -> tuple[Term | None, str | None]:
        """Return (predicted_term_or_None, predicted_class_or_None)."""
        key = self.spine_key(applied, library)
        counts = self.table.get(key)
        if not counts:
            self.unknown += 1
            return None, None
        klass = counts.most_common(1)[0][0]
        compressed = library.compress(applied) if library is not None else applied
        _, args = peel_spine(compressed)
        predicted = _term_from_class(klass, args, applied)
        return predicted, klass

    def observe(
        self,
        applied: Term,
        outcome: Term,
        status: str,
        steps: int,
        library: Library | None = None,
        predicted: Term | None = None,
        predicted_class: str | None = None,
    ) -> str:
        actual_class = classify_outcome(applied, outcome, status, steps)
        key = self.spine_key(applied, library)
        self.table[key][actual_class] += 1

        if predicted_class is None:
            return "new"
        self.attempts += 1
        class_hit = predicted_class == actual_class
        exact_hit = predicted is not None and predicted == outcome
        if class_hit:
            self.class_correct += 1
        if exact_hit:
            self.exact_correct += 1
            return "hit"
        if class_hit:
            return "class"
        return "miss"

    def score(self) -> float:
        if self.attempts == 0:
            return 0.0
        return self.exact_correct / self.attempts

    def class_score(self) -> float:
        if self.attempts == 0:
            return 0.0
        return self.class_correct / self.attempts

    def to_obj(self) -> dict:
        return {
            "kind": "spine",
            "attempts": self.attempts,
            "exact_correct": self.exact_correct,
            "class_correct": self.class_correct,
            "unknown": self.unknown,
            "table": {key: dict(counter) for key, counter in self.table.items()},
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Predictor":
        pred = cls()
        pred.attempts = int(obj.get("attempts", 0))
        pred.exact_correct = int(obj.get("exact_correct", obj.get("correct", 0)))
        pred.class_correct = int(obj.get("class_correct", 0))
        pred.unknown = int(obj.get("unknown", 0))
        if obj.get("kind") == "spine" or "table" in obj:
            for key, counts in obj.get("table", {}).items():
                pred.table[str(key)] = Counter({str(k): int(v) for k, v in counts.items()})
        return pred


def _term_from_class(klass: str, args: list[Term], applied: Term) -> Term | None:
    if klass == "existing primitive S" or klass == "primitive_S":
        return Atom("S")
    if klass == "existing primitive K" or klass == "primitive_K":
        return Atom("K")
    if klass == "identity" and args:
        return args[-1]
    if klass.startswith("copy_arg_"):
        try:
            idx = int(klass.split("_")[-1])
        except ValueError:
            return None
        if 0 <= idx < len(args):
            return args[idx]
    if klass == "stuck":
        return applied
    return None
