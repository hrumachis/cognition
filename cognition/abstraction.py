"""Propose and score reusable subterms via description length.

This is bootstrap compression machinery. It is an inductive bias:
v0 notices repeated structure by counting subterms and keeping a
chunk when the two-part code DL(L) + DL(D|L) shrinks.

It is not a human concept of "abstraction" given to the learner.
There is no understand_usefulness() callback.
"""

from __future__ import annotations

from dataclasses import dataclass

from cognition.library import Abstraction, Library
from core.limits import BIND_COST, MIN_ABSTRACTION_SIZE, MIN_DL_GAIN, MIN_OCCURRENCES
from core.term import Apply, Term, pretty, subterms, term_size
from storage.objects import content_hash


@dataclass(frozen=True, slots=True)
class Proposal:
    term: Term
    term_hash: str
    occurrences: int
    estimated_gain: float
    exact_gain: float | None = None


def term_dl(term: Term) -> int:
    """Node-count description length of a single term."""
    return term_size(term)


def library_dl(library: Library) -> int:
    """Cost of writing down every active definition."""
    total = 0
    for item in library.active_items():
        total += BIND_COST + term_dl(item.definition)
    return total


def archive_dl(terms: list[Term], library: Library) -> int:
    total = 0
    for term in terms:
        total += term_dl(library.compress(term))
    return total


def total_dl(terms: list[Term], library: Library) -> int:
    return library_dl(library) + archive_dl(terms, library)


def compression_ratio(raw_size: int, encoded_size: int) -> float:
    if encoded_size <= 0:
        return 1.0
    return raw_size / encoded_size


def compressed_subterm_stats(
    terms: list[Term],
    library: Library,
) -> tuple[dict[str, int], dict[str, Term]]:
    """Count subterms after compressing with the current library.

    Counting in the compressed language is what allows later abstractions
    to mention earlier ones. We do not count raw novelty of uncompressed
    trees — that path produced a wrapper tower of S-applied-to-previous-name.
    """
    counts: dict[str, int] = {}
    mapping: dict[str, Term] = {}
    for term in terms:
        compressed = library.compress(term)
        for sub in subterms(compressed):
            h = content_hash(sub)
            counts[h] = counts.get(h, 0) + 1
            mapping[h] = sub
    return counts, mapping


def propose(
    library: Library,
    archive_terms: list[Term],
    max_proposals: int,
    subterm_counts: dict[str, int] | None = None,
    subterm_terms: dict[str, Term] | None = None,
) -> list[Proposal]:
    """Rank frequent subterms by estimated DL gain; score the top few exactly."""
    if subterm_counts is None or subterm_terms is None:
        subterm_counts, subterm_terms = compressed_subterm_stats(archive_terms, library)

    defined = {content_hash(a.definition) for a in library.active_items()}

    ranked: list[Proposal] = []
    for h, count in subterm_counts.items():
        if count < MIN_OCCURRENCES:
            continue
        if h in defined:
            continue
        term = subterm_terms.get(h)
        if term is None or not isinstance(term, Apply):
            continue
        size = term_size(term)
        if size < MIN_ABSTRACTION_SIZE:
            continue
        # Estimated saving: each occurrence shrinks by (size - 1),
        # minus the cost of writing the definition.
        estimated = count * (size - 1) - (BIND_COST + size)
        if estimated < MIN_DL_GAIN:
            continue
        ranked.append(
            Proposal(term=term, term_hash=h, occurrences=count, estimated_gain=float(estimated))
        )

    ranked.sort(key=lambda p: (p.estimated_gain, p.occurrences, p.term_hash), reverse=True)

    scored: list[Proposal] = []
    old_dl = total_dl(archive_terms, library)
    for cand in ranked[:max_proposals]:
        gain = exact_gain(cand.term, library, archive_terms, old_dl)
        scored.append(
            Proposal(
                term=cand.term,
                term_hash=cand.term_hash,
                occurrences=cand.occurrences,
                estimated_gain=cand.estimated_gain,
                exact_gain=float(gain),
            )
        )
    scored.sort(key=lambda p: (p.exact_gain or 0.0, p.estimated_gain), reverse=True)
    return scored


def exact_gain(
    definition: Term,
    library: Library,
    archive_terms: list[Term],
    old_dl: int | None = None,
) -> int:
    if old_dl is None:
        old_dl = total_dl(archive_terms, library)
    trial = library.copy()
    name = trial.allocate_id()
    trial.add(
        Abstraction(
            id=name,
            definition=definition,
            parents=trial.parents_of(definition),
            discovery_tick=0,
            discovery_context="trial",
            dl_gain=0.0,
        )
    )
    new_dl = total_dl(archive_terms, trial)
    return old_dl - new_dl


def pretty_definition(term: Term) -> str:
    return pretty(term)
