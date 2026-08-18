"""Predeclared size-13 confirmation sample.

Selects 512 of the 16,896 size-13 {S,K} terms by smallest SHA-256 of
``salt || pretty_key(term)``. This module does not reduce terms and
must not import the reducer.
"""

from __future__ import annotations

import hashlib

from cognition.protocol import HOLDOUT_N, HOLDOUT_SALT, HOLDOUT_SIZE
from core.generator import pretty_key
from core.term import Apply, Atom, Term


def sk_terms_of_size(n: int) -> list[Term]:
    """All {S,K} applicative terms of node count n. Same recurrence as G0."""
    if n < 1 or n % 2 == 0:
        return []
    by_size: dict[int, list[Term]] = {1: [Atom("S"), Atom("K")]}
    for size in range(3, n + 1, 2):
        bucket: list[Term] = []
        need = size - 1
        for fsz in range(1, need, 2):
            asz = need - fsz
            if asz < 1:
                continue
            for func in by_size.get(fsz, ()):
                for arg in by_size.get(asz, ()):
                    bucket.append(Apply(func, arg))
        by_size[size] = bucket
    return by_size.get(n, [])


def holdout_key(term: Term, salt: str = HOLDOUT_SALT) -> str:
    payload = f"{salt}\n{pretty_key(term)}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def select_holdout(
    n: int = HOLDOUT_N,
    size: int = HOLDOUT_SIZE,
    salt: str = HOLDOUT_SALT,
) -> list[Term]:
    """Return ``n`` size-``size`` terms with the smallest committed hashes."""
    ranked = sorted(sk_terms_of_size(size), key=lambda t: holdout_key(t, salt))
    return ranked[:n]
