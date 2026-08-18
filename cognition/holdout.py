"""Predeclared size-15 confirmation sample.

Selects 512 size-15 {S,K} terms that are not probe-reachable from a
size≤13 program, by smallest SHA-256 of ``salt || pretty_key(term)``.
This module does not reduce terms and must not import the reducer.
"""

from __future__ import annotations

import hashlib
from functools import lru_cache

from cognition.protocol import HOLDOUT_N, HOLDOUT_SALT, HOLDOUT_SIZE, OFFICIAL_G0_MAX_SIZE
from core.generator import pretty_key
from core.term import Apply, Atom, Term, term_size


@lru_cache(maxsize=16)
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


def probe_reachable(term: Term, max_prog_size: int = OFFICIAL_G0_MAX_SIZE) -> bool:
    """True if term is P applied to 1–3 {S,K} args with |P| ≤ max_prog_size.

    Those programs can appear as training behavior.applied even when G0
    never emits the holdout size.
    """
    cur = term
    peeled = 0
    while (
        peeled < 3
        and isinstance(cur, Apply)
        and isinstance(cur.arg, Atom)
        and cur.arg.name in {"S", "K"}
    ):
        cur = cur.func
        peeled += 1
        if peeled >= 1 and term_size(cur) <= max_prog_size:
            return True
    return False


def holdout_key(term: Term, salt: str = HOLDOUT_SALT) -> str:
    payload = f"{salt}\n{pretty_key(term)}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def select_holdout(
    n: int = HOLDOUT_N,
    size: int = HOLDOUT_SIZE,
    salt: str = HOLDOUT_SALT,
    exclude_probe_reachable: bool = True,
) -> list[Term]:
    """Return ``n`` size-``size`` terms with the smallest committed hashes."""
    pool = sk_terms_of_size(size)
    if exclude_probe_reachable:
        pool = [t for t in pool if not probe_reachable(t)]
    ranked = sorted(pool, key=lambda t: holdout_key(t, salt))
    return ranked[:n]


@lru_cache(maxsize=1)
def holdout_pretty_keys() -> frozenset[str]:
    """Pretty-keys of the official H1/H3 holdout. H2 G0 must not emit these."""
    return frozenset(pretty_key(t) for t in select_holdout())


def holdout_overlap(archive, holdout: list[Term]) -> dict[str, int]:
    """Count holdout programs already seen as candidates or applied probes."""
    keys = {pretty_key(t) for t in holdout}
    candidates = {pretty_key(e.term) for e in archive.entries.values()}
    applied = {pretty_key(b.applied) for b in archive.behaviors}
    cand_hit = keys & candidates
    app_hit = keys & applied
    return {
        "holdout_n": len(keys),
        "candidate_overlap": len(cand_hit),
        "applied_overlap": len(app_hit),
        "any_overlap": len(cand_hit | app_hit),
    }
