"""Propose anti-unified schemas from repeated ground subterms.

Exact chunks remain the v3 mechanism. This adds parameterized
patterns such as ``S (K X0)`` inferred from several concrete trees.
"""

from __future__ import annotations

from cognition.library import Library
from core.limits import BIND_COST, MIN_ABSTRACTION_SIZE, MIN_DL_GAIN, MIN_OCCURRENCES
from core.schema import (
    anti_unify,
    is_schema_pattern,
    is_valid_schema,
    match_schema,
    n_schema_vars,
    schema_use_size,
    schema_var_names,
)
from core.term import Apply, Term, subterms, term_size
from storage.objects import content_hash


SCHEMA_PAIR_CAP = 48


def propose_schemas(
    library: Library,
    archive_terms: list[Term],
    subterm_counts: dict[str, int],
    subterm_terms: dict[str, Term],
    blocked: set[str],
) -> list:
    from cognition.abstraction import Proposal

    pool: list[tuple[int, str, Term]] = []
    for h, count in subterm_counts.items():
        if count < 2:
            continue
        term = subterm_terms.get(h)
        if term is None or not isinstance(term, Apply):
            continue
        if is_schema_pattern(term):
            continue
        if term_size(term) < MIN_ABSTRACTION_SIZE:
            continue
        pool.append((count, h, term))
    pool.sort(key=lambda item: (-item[0], item[1]))
    pool = pool[:SCHEMA_PAIR_CAP]

    patterns: dict[str, Term] = {}
    for i, (_, _, left) in enumerate(pool):
        for _, _, right in pool[i + 1 :]:
            pattern = anti_unify(left, right)
            if not is_valid_schema(pattern, min_size=MIN_ABSTRACTION_SIZE):
                continue
            ph = content_hash(pattern)
            if ph in blocked:
                continue
            patterns[ph] = pattern

    ranked: list[Proposal] = []
    for ph, pattern in patterns.items():
        matches = schema_support(pattern, subterm_counts, subterm_terms)
        if matches < MIN_OCCURRENCES:
            continue
        size = term_size(pattern)
        estimated = matches * (size - schema_use_size(n_schema_vars(pattern))) - (
            BIND_COST + size
        )
        if estimated < MIN_DL_GAIN:
            continue
        ranked.append(
            Proposal(
                term=pattern,
                term_hash=ph,
                occurrences=matches,
                estimated_gain=float(estimated),
                kind="schema",
            )
        )
    return ranked


def schema_support(
    pattern: Term,
    subterm_counts: dict[str, int],
    subterm_terms: dict[str, Term],
) -> int:
    """Match count from the compressed-subterm index. Equivalent to a full scan."""
    names = schema_var_names(pattern)
    n = 0
    for h, count in subterm_counts.items():
        term = subterm_terms.get(h)
        if term is None:
            continue
        subst = match_schema(pattern, term)
        if subst is not None and all(v in subst for v in names):
            n += count
    return n


def schema_support_brute(pattern: Term, terms: list[Term]) -> int:
    """Full-scan support. Tests prove this equals ``schema_support``."""
    names = schema_var_names(pattern)
    n = 0
    for term in terms:
        for sub in subterms(term):
            subst = match_schema(pattern, sub)
            if subst is not None and all(v in subst for v in names):
                n += 1
    return n
