"""Learned P(future useful | candidate features).

Updated only from completed probation trials. Never authorizes a
promotion — probation remains the ground-truth future test.

Empty model is uniform (Laplace), so ranking falls back to historical
estimated gain. That keeps short runs equivalent to the exact-chunk
baseline until real trial evidence exists.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from core.term import Term, referenced_names, term_size


def size_bucket(n: int) -> str:
    if n <= 5:
        return "5"
    if n <= 7:
        return "7"
    if n <= 9:
        return "9"
    return "11+"


def occ_bucket(n: int) -> str:
    if n <= 5:
        return "4-5"
    if n <= 8:
        return "6-8"
    return "9+"


def gain_bucket(gain: float) -> str:
    if gain < 5:
        return "2-4"
    if gain < 11:
        return "5-10"
    return "11+"


def depth_bucket(depth: int) -> str:
    return "2+" if depth > 1 else "1"


def _feature_table() -> dict[str, Counter[str]]:
    return defaultdict(Counter)


def candidate_features(
    definition: Term,
    *,
    occurrences: int,
    historical_gain: float,
    behavior_class: str,
    depth: int,
    kind: str,
) -> dict[str, str]:
    return {
        "size": size_bucket(term_size(definition)),
        "occ": occ_bucket(occurrences),
        "gain": gain_bucket(historical_gain),
        "class": behavior_class or "unknown",
        "learned": "1" if referenced_names(definition) else "0",
        "depth": depth_bucket(depth),
        "kind": kind if kind in {"exact", "schema"} else "exact",
    }


class ProposalModel:
    """Independent Laplace tables combined by mean log-odds."""

    def __init__(self) -> None:
        self.tables: dict[str, dict[str, Counter[str]]] = defaultdict(_feature_table)
        self.gain_sum: dict[str, float] = defaultdict(float)
        self.gain_n: dict[str, int] = defaultdict(int)
        self.n_useful = 0
        self.n_trials = 0

    def p_useful(self, feats: dict[str, str]) -> float:
        logits: list[float] = []
        for name, value in feats.items():
            counts = self.tables[name][value]
            useful = counts.get("useful", 0)
            total = useful + counts.get("useless", 0)
            p = (useful + 1.0) / (total + 2.0)
            p = min(max(p, 1e-6), 1.0 - 1e-6)
            logits.append(math.log(p / (1.0 - p)))
        if not logits:
            return 0.5
        mean = sum(logits) / len(logits)
        return 1.0 / (1.0 + math.exp(-mean))

    def expected_value(self, feats: dict[str, str], estimated_gain: float) -> float:
        p = self.p_useful(feats)
        key = feats.get("class", "unknown")
        n = self.gain_n.get(key, 0)
        cond = (self.gain_sum[key] / n) if n > 0 else estimated_gain
        if cond <= 0:
            cond = estimated_gain
        return p * cond

    def observe(self, feats: dict[str, str], useful: bool, future_saving: float) -> None:
        label = "useful" if useful else "useless"
        for name, value in feats.items():
            self.tables[name][value][label] += 1
        self.n_trials += 1
        if useful:
            self.n_useful += 1
            key = feats.get("class", "unknown")
            self.gain_sum[key] += float(future_saving)
            self.gain_n[key] += 1

    def __getstate__(self) -> dict:
        return self.to_obj()

    def __setstate__(self, obj: dict) -> None:
        restored = ProposalModel.from_obj(obj)
        self.tables = restored.tables
        self.gain_sum = restored.gain_sum
        self.gain_n = restored.gain_n
        self.n_useful = restored.n_useful
        self.n_trials = restored.n_trials

    def to_obj(self) -> dict:
        tables = {
            feat: {val: dict(counter) for val, counter in values.items()}
            for feat, values in self.tables.items()
        }
        return {
            "tables": tables,
            "gain_sum": dict(self.gain_sum),
            "gain_n": dict(self.gain_n),
            "n_useful": self.n_useful,
            "n_trials": self.n_trials,
        }

    @classmethod
    def from_obj(cls, obj: dict) -> "ProposalModel":
        model = cls()
        for feat, values in obj.get("tables", {}).items():
            for val, counts in values.items():
                model.tables[str(feat)][str(val)] = Counter(
                    {str(k): int(v) for k, v in counts.items()}
                )
        model.gain_sum = defaultdict(
            float, {str(k): float(v) for k, v in obj.get("gain_sum", {}).items()}
        )
        model.gain_n = defaultdict(
            int, {str(k): int(v) for k, v in obj.get("gain_n", {}).items()}
        )
        model.n_useful = int(obj.get("n_useful", 0))
        model.n_trials = int(obj.get("n_trials", 0))
        return model
