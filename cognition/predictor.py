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

import math
from collections import Counter, defaultdict

from cognition.behavior import classify_outcome, peel_spine
from cognition.library import Library
from core.term import Atom, Term

# Predeclared class alphabet for the bounded SK probe experiment.
# First observation pays -log2(1/|CODEBOOK|) bits, not zero.
_COPY_ARGS = tuple(f"copy_arg_{i}" for i in range(16))
_DIVERGED = (
    "diverged:REDUCTION_LIMIT",
    "diverged:SIZE_LIMIT",
    "diverged:DEPTH_LIMIT",
)
CLASS_CODEBOOK: tuple[str, ...] = (
    "identity",
    "stuck",
    "novel",
    "existing primitive S",
    "existing primitive K",
    "constant",
    "other",
    *_COPY_ARGS,
    *_DIVERGED,
)
_CODEBOOK_SET = frozenset(CLASS_CODEBOOK)


class Predictor:
    def __init__(self) -> None:
        self.table: dict[str, Counter[str]] = defaultdict(Counter)
        self.head_table: dict[str, Counter[str]] = defaultdict(Counter)
        self.arity_table: dict[str, Counter[str]] = defaultdict(Counter)
        self.global_counts: Counter[str] = Counter()
        self.attempts = 0
        self.exact_correct = 0
        self.class_correct = 0
        self.unknown = 0
        self.log_loss_bits = 0.0
        self.baseline_log_loss_bits = 0.0
        self.head_log_loss_bits = 0.0
        self.arity_log_loss_bits = 0.0
        self.nll_count = 0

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
        update: bool = True,
    ) -> str:
        raw_class = classify_outcome(applied, outcome, status, steps)
        actual_class = raw_class if raw_class in _CODEBOOK_SET else "other"
        compressed = library.compress(applied) if library is not None else applied
        head, args = peel_spine(compressed)
        key = f"{head}:{len(args)}"
        arity_key = str(len(args))
        p_spine = _smoothed_prob(self.table.get(key, Counter()), actual_class)
        p_head = _smoothed_prob(self.head_table.get(head, Counter()), actual_class)
        p_arity = _smoothed_prob(self.arity_table.get(arity_key, Counter()), actual_class)
        p_maj = _smoothed_prob(self.global_counts, actual_class)
        self.log_loss_bits += -math.log2(p_spine)
        self.head_log_loss_bits += -math.log2(p_head)
        self.arity_log_loss_bits += -math.log2(p_arity)
        self.baseline_log_loss_bits += -math.log2(p_maj)
        self.nll_count += 1
        if update:
            self.table[key][actual_class] += 1
            self.head_table[head][actual_class] += 1
            self.arity_table[arity_key][actual_class] += 1
            self.global_counts[actual_class] += 1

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

    def bits_per_obs(self) -> float:
        if self.nll_count == 0:
            return 0.0
        return self.log_loss_bits / self.nll_count

    def baseline_bits_per_obs(self) -> float:
        if self.nll_count == 0:
            return 0.0
        return self.baseline_log_loss_bits / self.nll_count

    def bits_ratio(self) -> float:
        if self.log_loss_bits <= 0:
            return 1.0
        return self.baseline_log_loss_bits / self.log_loss_bits

    def coverage(self) -> float:
        if self.nll_count == 0:
            return 0.0
        return self.attempts / self.nll_count

    def to_obj(self) -> dict:
        return {
            "kind": "spine",
            "attempts": self.attempts,
            "exact_correct": self.exact_correct,
            "class_correct": self.class_correct,
            "unknown": self.unknown,
            "log_loss_bits": self.log_loss_bits,
            "baseline_log_loss_bits": self.baseline_log_loss_bits,
            "head_log_loss_bits": self.head_log_loss_bits,
            "arity_log_loss_bits": self.arity_log_loss_bits,
            "nll_count": self.nll_count,
            "global_counts": dict(self.global_counts),
            "table": {key: dict(counter) for key, counter in self.table.items()},
            "head_table": {key: dict(counter) for key, counter in self.head_table.items()},
            "arity_table": {key: dict(counter) for key, counter in self.arity_table.items()},
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "Predictor":
        pred = cls()
        pred.attempts = int(obj.get("attempts", 0))
        pred.exact_correct = int(obj.get("exact_correct", obj.get("correct", 0)))
        pred.class_correct = int(obj.get("class_correct", 0))
        pred.unknown = int(obj.get("unknown", 0))
        pred.log_loss_bits = float(obj.get("log_loss_bits", 0.0))
        pred.baseline_log_loss_bits = float(obj.get("baseline_log_loss_bits", 0.0))
        pred.head_log_loss_bits = float(obj.get("head_log_loss_bits", 0.0))
        pred.arity_log_loss_bits = float(obj.get("arity_log_loss_bits", 0.0))
        pred.nll_count = int(obj.get("nll_count", 0))
        pred.global_counts = Counter(
            {str(k): int(v) for k, v in obj.get("global_counts", {}).items()}
        )
        if obj.get("kind") == "spine" or "table" in obj:
            for key, counts in obj.get("table", {}).items():
                pred.table[str(key)] = Counter({str(k): int(v) for k, v in counts.items()})
        for key, counts in obj.get("head_table", {}).items():
            pred.head_table[str(key)] = Counter({str(k): int(v) for k, v in counts.items()})
        for key, counts in obj.get("arity_table", {}).items():
            pred.arity_table[str(key)] = Counter({str(k): int(v) for k, v in counts.items()})
        return pred


def _smoothed_prob(counts: Counter[str], klass: str, alpha: float = 1.0) -> float:
    n = sum(counts.values())
    k = len(CLASS_CODEBOOK)
    return (counts.get(klass, 0) + alpha) / (n + alpha * k)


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
