"""Propose and score reusable subterms via description length.

This is bootstrap compression machinery. It is an inductive bias:
v0 notices repeated structure by counting subterms and keeping a
chunk when the two-part code DL(L) + DL(D|L) shrinks.

It is not a human concept of "abstraction" given to the learner.
There is no understand_usefulness() callback.
"""

from __future__ import annotations

from dataclasses import dataclass

from cognition.library import STATUS_ACTIVE, Abstraction, Library
from core.limits import BIND_COST, MIN_ABSTRACTION_SIZE, MIN_DL_GAIN, MIN_OCCURRENCES
from core.schema import is_schema_pattern, match_schema
from core.term import Apply, Quote, Term, pretty, subterms, term_size
from storage.objects import content_hash


PROPOSE_CLASSIFY_CAP = 32


@dataclass(frozen=True, slots=True)
class Proposal:
    term: Term
    term_hash: str
    occurrences: int
    estimated_gain: float
    exact_gain: float | None = None
    kind: str = "exact"
    behavior_class: str = "unknown"
    model_p_useful: float = 0.5
    model_expected_value: float = 0.0
    historical_rank: int = 0
    model_rank: int = 0
    selection: str = "model"
    normal_form_pretty: str = ""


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
    ineligible: set[str] | None = None,
    model=None,
    allow_schemas: bool = True,
    stats_out: dict | None = None,
    compute: dict | None = None,
) -> list[Proposal]:
    """Rank eligible subterms, then exactly score the top ``max_proposals``.

    Ineligible hashes (already defined, rejected, or on probation) are
    removed before the cutoff so a handful of dead candidates cannot
    starve the rest of the ranking.

    When ``model`` has no trials, expected value is half the estimated
    gain, so the order matches historical compression ranking.
    """
    if subterm_counts is None or subterm_terms is None:
        subterm_counts, subterm_terms = compressed_subterm_stats(archive_terms, library)

    blocked = {content_hash(a.definition) for a in library.items.values()}
    if ineligible:
        blocked |= ineligible

    ranked: list[Proposal] = []
    for h, count in subterm_counts.items():
        if count < MIN_OCCURRENCES:
            continue
        if h in blocked:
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
            Proposal(
                term=term,
                term_hash=h,
                occurrences=count,
                estimated_gain=float(estimated),
                kind="exact",
            )
        )

    if allow_schemas:
        from cognition.schema import propose_schemas

        ranked.extend(
            propose_schemas(library, archive_terms, subterm_counts, subterm_terms, blocked)
        )

    if stats_out is not None:
        stats_out["schema_considered"] = sum(1 for p in ranked if p.kind == "schema")
        stats_out["exact_considered"] = sum(1 for p in ranked if p.kind == "exact")

    ranked.sort(key=lambda p: (p.estimated_gain, p.occurrences, p.term_hash), reverse=True)
    for i, prop in enumerate(ranked):
        ranked[i] = _with_ranks(prop, historical_rank=i + 1)

    shortlist = ranked[:PROPOSE_CLASSIFY_CAP]
    annotated = [_annotate_proposal(p, library, model, compute=compute) for p in shortlist]
    annotated.sort(
        key=lambda p: (p.model_expected_value, p.estimated_gain, p.occurrences, p.term_hash),
        reverse=True,
    )
    for i, prop in enumerate(annotated):
        annotated[i] = _with_ranks(prop, model_rank=i + 1)

    top = _select_with_exploration(annotated, ranked, max_proposals)
    scored: list[Proposal] = []
    old_dl = total_dl(archive_terms, library)
    gains = _score_gains(top, library, archive_terms, old_dl, compute=compute)
    for cand, gain in zip(top, gains):
        scored.append(
            Proposal(
                term=cand.term,
                term_hash=cand.term_hash,
                occurrences=cand.occurrences,
                estimated_gain=cand.estimated_gain,
                exact_gain=float(gain),
                kind=cand.kind,
                behavior_class=cand.behavior_class,
                model_p_useful=cand.model_p_useful,
                model_expected_value=cand.model_expected_value,
                historical_rank=cand.historical_rank,
                model_rank=cand.model_rank,
                selection=cand.selection,
                normal_form_pretty=cand.normal_form_pretty,
            )
        )
    scored.sort(key=lambda p: (p.exact_gain or 0.0, p.estimated_gain), reverse=True)
    return scored


def _with_ranks(
    prop: Proposal,
    *,
    historical_rank: int | None = None,
    model_rank: int | None = None,
    selection: str | None = None,
) -> Proposal:
    return Proposal(
        term=prop.term,
        term_hash=prop.term_hash,
        occurrences=prop.occurrences,
        estimated_gain=prop.estimated_gain,
        exact_gain=prop.exact_gain,
        kind=prop.kind,
        behavior_class=prop.behavior_class,
        model_p_useful=prop.model_p_useful,
        model_expected_value=prop.model_expected_value,
        historical_rank=prop.historical_rank if historical_rank is None else historical_rank,
        model_rank=prop.model_rank if model_rank is None else model_rank,
        selection=prop.selection if selection is None else selection,
        normal_form_pretty=prop.normal_form_pretty,
    )


def _annotate_proposal(prop: Proposal, library: Library, model, compute: dict | None = None) -> Proposal:
    from cognition.behavior import classify_definition
    from cognition.proposal_model import candidate_features
    from core.limits import Limits

    classify_steps: list[int] = []
    bclass, nf = classify_definition(prop.term, library.lookup, Limits(), steps_out=classify_steps)
    if compute is not None:
        compute["classify_calls"] = compute.get("classify_calls", 0) + 1
        compute["classify_steps"] = compute.get("classify_steps", 0) + sum(classify_steps)
    depth = 1
    parents = library.parents_of(prop.term)
    if parents:
        depth = 1 + max(library.depth_of(p) for p in parents)
    feats = candidate_features(
        prop.term,
        occurrences=prop.occurrences,
        historical_gain=prop.estimated_gain,
        behavior_class=bclass,
        depth=depth,
        kind=prop.kind,
    )
    if model is None:
        p_useful = 0.5
        value = prop.estimated_gain
    else:
        p_useful = model.p_useful(feats)
        value = model.expected_value(feats, prop.estimated_gain)
    return Proposal(
        term=prop.term,
        term_hash=prop.term_hash,
        occurrences=prop.occurrences,
        estimated_gain=prop.estimated_gain,
        exact_gain=prop.exact_gain,
        kind=prop.kind,
        behavior_class=bclass,
        model_p_useful=p_useful,
        model_expected_value=value,
        historical_rank=prop.historical_rank,
        model_rank=prop.model_rank,
        selection=prop.selection,
        normal_form_pretty=pretty(nf),
    )


def _select_with_exploration(
    model_ranked: list[Proposal],
    mdl_ranked: list[Proposal],
    max_proposals: int,
) -> list[Proposal]:
    """Take the best model picks, then one deterministic MDL exploration slot."""
    if max_proposals <= 0 or not model_ranked:
        return []
    n_explore = 1 if max_proposals >= 2 else 0
    n_model = max_proposals - n_explore
    chosen: list[Proposal] = []
    seen: set[str] = set()
    for prop in model_ranked:
        if len(chosen) >= n_model:
            break
        chosen.append(_with_ranks(prop, selection="model"))
        seen.add(prop.term_hash)
    if n_explore:
        for prop in mdl_ranked:
            if prop.term_hash in seen:
                continue
            # Prefer the already-classified copy when the explorer is on the shortlist.
            match = next((p for p in model_ranked if p.term_hash == prop.term_hash), prop)
            chosen.append(_with_ranks(match, selection="explore"))
            break
    return chosen


def _score_gains(
    cands: list[Proposal],
    library: Library,
    archive_terms: list[Term],
    old_dl: int,
    compute: dict | None = None,
) -> list[int]:
    # Live ticks stay serial. Spawning a Windows process pool every
    # propose step pickles the whole archive and turns Ctrl+C into
    # worker KeyboardInterrupt dumps. Ablation still uses map_ordered.
    gains: list[int] = []
    for cand in cands:
        work: list[int] = []
        gains.append(exact_gain(cand.term, library, archive_terms, old_dl, work_out=work))
        if compute is not None:
            compute["exact_score_calls"] = compute.get("exact_score_calls", 0) + 1
            compute["exact_score_compressions"] = compute.get("exact_score_compressions", 0) + sum(work)
    return gains


def _exact_gain_job(job: tuple) -> int:
    definition, library, archive_terms, old_dl = job
    return exact_gain(definition, library, archive_terms, old_dl)


def _contains(haystack: Term, needle: Term) -> bool:
    if haystack == needle:
        return True
    if isinstance(haystack, Apply):
        return _contains(haystack.func, needle) or _contains(haystack.arg, needle)
    if isinstance(haystack, Quote):
        return _contains(haystack.body, needle)
    return False


def _schema_occurs(haystack: Term, pattern: Term) -> bool:
    for sub in subterms(haystack):
        if match_schema(pattern, sub) is not None:
            return True
    return False


def affected_terms(definition: Term, library: Library, archive_terms: list[Term]) -> list[Term]:
    """Terms whose encoding can change if `definition` becomes a name."""
    out: list[Term] = []
    schema = is_schema_pattern(definition)
    for term in archive_terms:
        if schema:
            if _schema_occurs(term, definition) or _schema_occurs(library.compress(term), definition):
                out.append(term)
        elif _contains(term, definition) or _contains(library.compress(term), definition):
            out.append(term)
    return out


def exact_gain(
    definition: Term,
    library: Library,
    archive_terms: list[Term],
    old_dl: int | None = None,
    work_out: list[int] | None = None,
) -> int:
    """Exact DL gain of adding `definition`. Only recompresses affected terms."""
    if old_dl is None:
        old_dl = total_dl(archive_terms, library)
    hit = affected_terms(definition, library, archive_terms)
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
            status=STATUS_ACTIVE,
        )
    )
    old_part = 0
    new_part = 0
    for term in hit:
        old_part += term_dl(library.compress(term))
        new_part += term_dl(trial.compress(term))
    if work_out is not None:
        work_out.append(2 * len(hit))
    # library_dl grows by BIND_COST + |definition|; unaffected encodings stay put.
    return old_part - new_part - BIND_COST - term_dl(definition)


def exact_gain_full(
    definition: Term,
    library: Library,
    archive_terms: list[Term],
    old_dl: int | None = None,
) -> int:
    """Brute-force total_dl comparison. Used to prove exact_gain equivalence."""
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
            status=STATUS_ACTIVE,
        )
    )
    return old_dl - total_dl(archive_terms, trial)


def pretty_definition(term: Term) -> str:
    return pretty(term)
