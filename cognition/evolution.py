"""One cognitive tick: generate, probe, measure, maybe change C.

Self-improvement means changing cognitive structures, never host Python.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cognition.abstraction import archive_dl, propose, total_dl
from cognition.behavior import (
    classify_definition,
    observe_program,
    pretty_context,
)
from cognition.library import Abstraction
from cognition.probation import ProbationCandidate
from cognition.state import CognitiveState
from core.limits import MIN_DL_GAIN, Limits
from core.term import pretty, term_size
from storage.objects import content_hash


@dataclass
class StepEvent:
    kind: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepResult:
    events: list[StepEvent]
    display: dict[str, Any]


def cognitive_step(
    state: CognitiveState,
    limits: Limits,
    *,
    allow_promote: bool = True,
) -> StepResult:
    state.tick += 1
    state.stats.ticks = state.tick
    events: list[StepEvent] = []

    seen = state.archive.seen_keys()
    candidate, generator = state.search.next_candidate(seen, state.library)

    display: dict[str, Any] = {
        "tick": state.tick,
        "kind": "tick",
        "exhausted": candidate is None,
        "generator": generator,
    }

    if candidate is None:
        events.append(StepEvent("EXHAUSTED", {"generator": generator}))
        if allow_promote:
            _maybe_retire(state, limits, events)
        return StepResult(events, display)

    # Prequential: each predeclared probe is predicted before it is reduced.
    behaviors = observe_program(
        candidate,
        state.library.lookup,
        limits,
        state.tick,
        generator,
        predictor=state.predictor,
        library=state.library,
    )
    primary = max(behaviors, key=lambda b: (b.steps, b.computed, -len(b.args)))
    pred_status = "prequential"

    is_new = state.archive.add(
        term=candidate,
        result=primary.outcome if primary.status == "NORMAL" else None,
        status=primary.status,
        steps=primary.steps,
        tick=state.tick,
        max_new_subterms=limits.max_archive_growth_per_cycle,
        generator=generator,
    )
    for beh in behaviors:
        added = state.archive.add_behavior(beh, lookup=state.library.lookup)
        if added:
            state.stats.unique_behaviors += 1
            if beh.computed:
                state.stats.computed_behaviors += 1
    state.stats.unique_results = len(state.archive.result_hashes)

    state.stats.terms_executed += 1
    state.stats.total_reduction_steps += sum(b.steps for b in behaviors)
    state.stats.unique_terms = len(state.archive)

    already: set[str] = set()
    transfer_hits: list[str] = []
    first_by_name: dict[str, Any] = {}
    for beh in behaviors:
        if beh.steps <= 0:
            continue
        compressed = state.library.compress(beh.applied)
        hits, first = state.library.transfer_hits(
            compressed,
            state.tick,
            generator=generator,
            heldout=state.heldout,
            already=already,
        )
        transfer_hits.extend(hits)
        for name in first:
            first_by_name[name] = beh

    for name, beh in first_by_name.items():
        item = state.library.get(name)
        if item is None:
            continue
        events.append(
            StepEvent(
                "TRANSFER",
                {
                    "id": name,
                    "natural_future_reuse": item.natural_future_reuse,
                    "heldout_reuse": item.heldout_reuse,
                    "g1_reuse": item.g1_reuse,
                    "context": pretty_context(beh.args),
                    "outcome": pretty(beh.outcome),
                    "applied": pretty(beh.applied),
                    "note": "natural reuse on later untouched G0/held-out data",
                },
            )
        )
        display["kind"] = "transfer"

    if allow_promote and generator == "G0":
        _observe_and_review_probation(state, limits, behaviors, events, display)

    events.append(
        StepEvent(
            "EXECUTE",
            {
                "candidate": pretty(candidate),
                "candidate_hash": content_hash(candidate),
                "candidate_size": term_size(candidate),
                "result": pretty(primary.outcome),
                "result_size": term_size(primary.outcome),
                "status": primary.status,
                "reductions": primary.steps,
                "probes": len(behaviors),
                "behavior_class": primary.behavior_class,
                "context": pretty_context(primary.args),
                "prediction": pred_status,
                "generator": generator,
                "transferred": transfer_hits,
                "new": is_new,
            },
        )
    )

    display.update(
        {
            "candidate": pretty(candidate),
            "candidate_size": term_size(candidate),
            "result": pretty(primary.outcome),
            "result_size": term_size(primary.outcome),
            "status": primary.status,
            "reductions": primary.steps,
            "behavior_class": primary.behavior_class,
            "context": pretty_context(primary.args),
            "prediction": pred_status,
            "library_size": len(state.library.alphabet()),
            "archive": len(state.archive),
            "generator": generator,
        }
    )

    if allow_promote:
        _consider_abstractions(state, limits, events, display)
        _maybe_retire(state, limits, events)
    return StepResult(events, display)


def _consider_abstractions(
    state: CognitiveState,
    limits: Limits,
    events: list[StepEvent],
    display: dict[str, Any],
) -> None:
    experience = state.archive.experience_terms()
    if len(experience) < 2:
        return
    if limits.propose_every > 1 and state.tick % limits.propose_every != 0:
        return
    ineligible = set(state.archive.rejected_hashes)
    ineligible |= {content_hash(c.definition) for c in state.probation}
    propose_stats: dict[str, int] = {}
    propose_compute: dict[str, int] = {}
    proposals = propose(
        library=state.library,
        archive_terms=experience,
        max_proposals=limits.max_proposals_per_tick,
        ineligible=ineligible,
        model=state.proposal_model,
        allow_schemas=limits.allow_schemas,
        stats_out=propose_stats,
        compute=propose_compute,
    )
    state.stats.proposal_classify_calls += propose_compute.get("classify_calls", 0)
    state.stats.proposal_classify_reduction_steps += propose_compute.get("classify_steps", 0)
    state.stats.proposal_exact_score_calls += propose_compute.get("exact_score_calls", 0)
    state.stats.proposal_exact_score_compressions += propose_compute.get(
        "exact_score_compressions", 0
    )
    state.stats.schema_candidates_considered += propose_stats.get("schema_considered", 0)
    state.stats.exact_candidates_considered += propose_stats.get("exact_considered", 0)
    state.stats.proposals_evaluated += len(proposals)
    for prop in proposals:
        if prop.kind == "schema":
            state.stats.schema_candidates_tested += 1
        else:
            state.stats.exact_candidates_tested += 1
    accepted = 0
    for prop in proposals:
        gain = prop.exact_gain if prop.exact_gain is not None else 0.0
        if gain < MIN_DL_GAIN:
            state.archive.mark_rejected(prop.term_hash)
            state.stats.abstractions_rejected += 1
            events.append(
                StepEvent(
                    "REJECT",
                    {
                        "definition": pretty(prop.term),
                        "definition_size": term_size(prop.term),
                        "occurrences": prop.occurrences,
                        "gain": gain,
                        "reason": "no_dl_improvement",
                    },
                )
            )
            continue
        if accepted >= limits.max_abstractions_accepted_per_tick:
            break
        if _start_probation(state, prop, float(gain), events):
            accepted += 1
            display["kind"] = "probation"

    if accepted:
        display["abstractions"] = len(state.library.items)
        display["active"] = len(state.library.promoted_items())
        display["probation"] = len(state.probation)


def _start_probation(
    state: CognitiveState,
    prop,
    gain: float,
    events: list[StepEvent],
) -> bool:
    """Historical MDL gate only. Does not change the cognitive library or version."""
    definition = prop.term
    occurrences = prop.occurrences
    kind = prop.kind
    baseline_ids = state.library.promoted_names()
    if prop.behavior_class and prop.behavior_class != "unknown":
        bclass = prop.behavior_class
        nf_pretty = prop.normal_form_pretty or pretty(definition)
        nf = definition
    else:
        classify_steps: list[int] = []
        bclass, nf = classify_definition(
            definition, state.library.lookup, Limits(), steps_out=classify_steps
        )
        state.stats.proposal_classify_calls += 1
        state.stats.proposal_classify_reduction_steps += sum(classify_steps)
        nf_pretty = pretty(nf)
    trial = Abstraction(
        id="_trial",
        definition=definition,
        parents=state.library.parents_of(definition),
        discovery_tick=state.tick,
        discovery_context=f"probation@tick{state.tick}",
        dl_gain=gain,
    )
    experience = state.archive.experience_terms()
    old_dl = total_dl(experience, state.library.language_view(baseline_ids))
    new_dl = total_dl(experience, state.library.language_view(baseline_ids, extra=trial))
    if old_dl - new_dl < MIN_DL_GAIN:
        state.archive.mark_rejected(content_hash(definition))
        state.stats.abstractions_rejected += 1
        events.append(
            StepEvent(
                "REJECT",
                {
                    "definition": pretty(definition),
                    "reason": "candidate_dl_not_better",
                    "old_dl": old_dl,
                    "new_dl": new_dl,
                },
            )
        )
        return False

    name = state.library.allocate_id()
    cand = ProbationCandidate(
        id=name,
        definition=definition,
        proposal_tick=state.tick,
        historical_dl_gain=gain,
        historical_occurrences=occurrences,
        parents=state.library.parents_of(definition),
        base_ids=baseline_ids,
        base_version=state.version,
        behavior_class=bclass,
        normal_form_pretty=nf_pretty,
        kind=kind,
        model_p_useful=prop.model_p_useful,
        model_expected_value=prop.model_expected_value,
        historical_rank=prop.historical_rank,
        model_rank=prop.model_rank,
        selection=prop.selection,
    )
    state.probation.append(cand)
    state.stats.probations_started += 1
    if kind == "schema":
        state.stats.schema_probations += 1
    else:
        state.stats.exact_probations += 1
    state.stats.macro_ticks.append(state.tick)
    state.stats.last_macro = name
    state.stats.last_macro_tick = state.tick
    depth = 1
    if cand.parents:
        depth = 1 + max(state.library.depth_of(p) for p in cand.parents)
    events.append(
        StepEvent(
            "PROBATION_STARTED",
            {
                "id": name,
                "syntax": pretty(definition),
                "normal_form": nf_pretty,
                "historical_occurrences": occurrences,
                "past_dl_gain": int(gain),
                "behavior_class": bclass,
                "definition_size": term_size(definition),
                "parents": list(cand.parents),
                "depth": depth,
                "proposal_kind": kind,
                "base_version": state.version,
                "old_dl": old_dl,
                "new_dl": new_dl,
            },
        )
    )
    return True


def _observe_and_review_probation(
    state: CognitiveState,
    limits: Limits,
    behaviors: list,
    events: list[StepEvent],
    display: dict[str, Any],
) -> None:
    window = limits.probation_window
    tau = limits.probation_tau
    min_programs = limits.probation_min_helpful_programs
    computed = [b for b in behaviors if b.computed and b.generator == "G0"]
    for beh in computed:
        for cand in list(state.probation):
            if beh.tick <= cand.proposal_tick:
                continue
            if cand.behaviors_seen >= window:
                continue
            cand.observe(beh, state.library)

    still: list[ProbationCandidate] = []
    for cand in state.probation:
        if cand.behaviors_seen < window:
            still.append(cand)
            continue
        score = cand.score
        programs = len(cand.helpful_programs)
        useful = cand.score > 0
        _update_proposal_model(state, cand, useful)
        if useful:
            if cand.kind == "schema":
                state.stats.schema_positive += 1
            else:
                state.stats.exact_positive += 1
        if score > tau and programs >= min_programs:
            state.probation_log.append(cand.to_trial("promote", state.tick))
            _promote_candidate(state, cand, events, display)
        else:
            state.stats.probations_failed += 1
            state.archive.mark_rejected(content_hash(cand.definition))
            state.probation_log.append(cand.to_trial("reject", state.tick))
            events.append(
                StepEvent(
                    "REJECT",
                    {
                        "id": cand.id,
                        "reason": "failed_probation",
                        "future_dl_gain": score,
                        "contexts": len(cand.helpful_contexts),
                        "helpful_programs": programs,
                        "helpful_uses": cand.helpful_uses,
                        "window": cand.behaviors_seen,
                        "tau": tau,
                        "min_helpful_programs": min_programs,
                    },
                )
            )
    state.probation = still


def _update_proposal_model(state: CognitiveState, cand: ProbationCandidate, useful: bool) -> None:
    from cognition.proposal_model import candidate_features

    depth = 1
    if cand.parents:
        depth = 1 + max(state.library.depth_of(p) for p in cand.parents)
    feats = candidate_features(
        cand.definition,
        occurrences=cand.historical_occurrences,
        historical_gain=cand.historical_dl_gain,
        behavior_class=cand.behavior_class,
        depth=depth,
        kind=cand.kind,
    )
    state.proposal_model.observe(feats, useful, cand.score)


def _promote_candidate(
    state: CognitiveState,
    cand: ProbationCandidate,
    events: list[StepEvent],
    display: dict[str, Any],
) -> None:
    previous = state.library.copy()
    abstr = cand.ghost()
    state.prev_library = previous
    state.library.install(abstr)
    parent = state.version
    state.version += 1
    state.stats.macros_promoted += 1
    if cand.kind == "schema":
        state.stats.schema_promoted += 1
    else:
        state.stats.exact_promoted += 1
    state.library_snapshots = {0: state.library_snapshots.get(0, previous)}
    state.history.append(
        state.history[-1].__class__(
            version=state.version,
            tick=state.tick,
            parent=parent,
            reason=f"promote:{cand.id}",
            library_ids=state.library.active_names(),
        )
    )
    events.append(
        StepEvent(
            "PROMOTE",
            {
                "id": cand.id,
                "future_dl_gain": cand.score,
                "contexts": len(cand.helpful_contexts),
                "helpful_programs": len(cand.helpful_programs),
                "helpful_uses": cand.helpful_uses,
                "window": cand.behaviors_seen,
            },
        )
    )
    events.append(
        StepEvent(
            "DISCOVERY",
            {
                "id": cand.id,
                "future_dl_gain": cand.score,
                "contexts": len(cand.helpful_contexts),
                "helpful_programs": len(cand.helpful_programs),
                "natural_future_reuse": 0,
                "heldout_reuse": 0,
                "note": "shadow future test: G_A > τ with ≥2 helpful source programs",
            },
        )
    )
    state.stats.discovery_ticks.append(state.tick)
    state.stats.last_discovery = cand.id
    state.stats.last_discovery_tick = state.tick
    display["kind"] = "discovery"


def rollback(state: CognitiveState, reason: str) -> bool:
    if state.version <= 0:
        return False
    current = state.history[-1]
    restored = None
    if state.prev_library is not None:
        restored = state.prev_library.copy()
    else:
        parent_id = current.parent
        if parent_id is not None and parent_id in state.library_snapshots:
            restored = state.library_snapshots[parent_id].copy()
    if restored is None:
        return False
    state.library = restored
    state.prev_library = None
    state.version = current.parent if current.parent is not None else 0
    state.stats.rollbacks += 1
    state.history.append(
        current.__class__(
            version=state.version,
            tick=state.tick,
            parent=current.version,
            reason=f"rollback:{reason}",
            library_ids=state.library.active_names(),
        )
    )
    return True


def _maybe_retire(
    state: CognitiveState,
    limits: Limits,
    events: list[StepEvent],
) -> None:
    if limits.retire_every <= 0:
        return
    if state.tick % limits.retire_every != 0:
        return
    active = state.library.active_items()
    if not active:
        return
    eligible = [a for a in active if state.library.can_retire(a.id)]
    if not eligible:
        return
    candidate = sorted(
        eligible, key=lambda a: (a.reuse_count, a.discovery_tick, a.id)
    )[0]
    if candidate.reuse_count > 0 and (state.tick - candidate.discovery_tick) < limits.retire_every:
        return
    previous = state.library.copy()
    trial = state.library.copy()
    if not trial.retire(candidate.id):
        return
    old_dl = total_dl(state.archive.experience_terms(), state.library)
    new_dl = total_dl(state.archive.experience_terms(), trial)
    if new_dl < old_dl:
        parent = state.version
        state.prev_library = previous
        state.library = trial
        state.version += 1
        state.stats.macros_retired += 1
        state.library_snapshots = {0: state.library_snapshots.get(0, previous)}
        state.history.append(
            state.history[-1].__class__(
                version=state.version,
                tick=state.tick,
                parent=parent,
                reason=f"retire:{candidate.id}",
                library_ids=state.library.active_names(),
            )
        )
        events.append(
            StepEvent(
                "RETIRE",
                {
                    "id": candidate.id,
                    "old_dl": old_dl,
                    "new_dl": new_dl,
                    "future_reuse": candidate.future_reuse,
                },
            )
        )


def library_status_payload(state: CognitiveState) -> dict[str, Any]:
    outcomes = state.archive.outcome_terms()
    diagnostic = state.archive.experience_terms()
    outcome_raw = sum(term_size(t) for t in outcomes) or 1
    outcome_given_l = archive_dl(outcomes, state.library) if outcomes else 1
    diag_raw = sum(term_size(t) for t in diagnostic) or 1
    diag_enc = total_dl(diagnostic, state.library)
    return {
        "abstractions": len(state.library.items),
        "active": len(state.library.promoted_items()),
        "probation": len(state.probation),
        "outcome_raw": outcome_raw,
        "outcome_given_l": outcome_given_l,
        "outcome_compression": round(outcome_raw / max(outcome_given_l, 1), 4),
        "archive_raw_size": diag_raw,
        "encoded_size": diag_enc,
        "diagnostic_compression": round(diag_raw / max(diag_enc, 1), 4),
        "max_depth": state.library.max_depth(),
        "version": state.version,
        "behaviors": len(state.archive.behaviors),
        "computed": state.stats.computed_behaviors,
    }


def count_proposals(state: CognitiveState, limits: Limits) -> int:
    experience = state.archive.experience_terms()
    if len(experience) < 2:
        return 0
    return len(
        propose(
            library=state.library,
            archive_terms=experience,
            max_proposals=limits.max_proposals_per_tick,
            ineligible=set(state.archive.rejected_hashes)
            | {content_hash(c.definition) for c in state.probation},
            model=state.proposal_model,
            allow_schemas=limits.allow_schemas,
        )
    )
