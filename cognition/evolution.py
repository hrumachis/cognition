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
from cognition.library import (
    STATUS_ACTIVE,
    STATUS_PROBATION,
    Abstraction,
)
from cognition.state import CognitiveState
from core.limits import BIND_COST, MIN_DL_GAIN, Limits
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

    if generator == "G0":
        _note_probation_window(state, behaviors)

    if allow_promote:
        _review_probation(state, limits, events, display)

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
    proposals = propose(
        library=state.library,
        archive_terms=experience,
        max_proposals=limits.max_proposals_per_tick,
    )
    state.stats.proposals_evaluated += len(proposals)
    accepted = 0
    for prop in proposals:
        if prop.term_hash in state.archive.rejected_hashes:
            continue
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
        _accept_probation(state, prop.term, float(gain), prop.occurrences, events)
        accepted += 1
        display["kind"] = "macro"

    if accepted:
        display["abstractions"] = len(state.library.items)
        display["active"] = len(state.library.active_items())


def _accept_probation(
    state: CognitiveState,
    definition: Term,
    gain: float,
    occurrences: int,
    events: list[StepEvent],
) -> None:
    """Historical MDL benefit only. The name is not promoted yet."""
    previous = state.library.copy()
    name = state.library.allocate_id()
    bclass, nf = classify_definition(definition, state.library.lookup, Limits())
    abstr = Abstraction(
        id=name,
        definition=definition,
        parents=state.library.parents_of(definition),
        discovery_tick=state.tick,
        discovery_context=f"compression@tick{state.tick}",
        dl_gain=gain,
        discovery_occurrences=occurrences,
        future_reuse=0,
        helped=0,
        active=True,
        status=STATUS_PROBATION,
        behavior_class=bclass,
        normal_form_pretty=pretty(nf),
    )
    candidate_lib = previous.copy()
    candidate_lib.next_serial = state.library.next_serial
    candidate_lib.add(abstr)
    old_dl = total_dl(state.archive.experience_terms(), previous)
    new_dl = total_dl(state.archive.experience_terms(), candidate_lib)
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
        return

    state.prev_library = previous
    state.library = candidate_lib
    state.version += 1
    state.stats.abstractions_accepted += 1
    state.stats.macro_ticks.append(state.tick)
    state.stats.last_macro = name
    state.stats.last_macro_tick = state.tick
    state.history.append(
        state.history[-1].__class__(
            version=state.version,
            tick=state.tick,
            parent=state.version - 1,
            reason=f"probation:{name}",
            library_ids=state.library.active_names(),
        )
    )
    state.library_snapshots = {0: state.library_snapshots.get(0, previous)}

    events.append(
        StepEvent(
            "MACRO_ACCEPTED",
            {
                "id": name,
                "syntax": pretty(definition),
                "normal_form": pretty(nf),
                "historical_occurrences": occurrences,
                "past_dl_gain": int(gain),
                "status": STATUS_PROBATION,
                "future_reuse": 0,
                "g1_reuse": 0,
                "natural_future_reuse": 0,
                "heldout_reuse": 0,
                "behavior_class": bclass,
                "definition_size": term_size(definition),
                "parents": list(abstr.parents),
                "depth": state.library.depth_of(name),
                "old_dl": old_dl,
                "new_dl": new_dl,
            },
        )
    )


def _note_probation_window(state: CognitiveState, behaviors: list) -> None:
    computed = [b for b in behaviors if b.computed]
    if not computed:
        return
    for item in state.library.probation_items():
        if state.tick <= item.discovery_tick:
            continue
        item.probation_g0_seen += 1
        ctx = {pretty_context(b.args) for b in computed}
        item.probation_contexts = tuple(sorted(set(item.probation_contexts) | ctx))


def _review_probation(
    state: CognitiveState,
    limits: Limits,
    events: list[StepEvent],
    display: dict[str, Any],
) -> None:
    window = limits.probation_window
    tau = limits.probation_tau
    min_ctx = limits.probation_min_contexts
    for item in list(state.library.probation_items()):
        if item.probation_g0_seen < window:
            continue
        outcomes = [
            b.outcome
            for b in state.archive.behaviors
            if b.tick > item.discovery_tick and b.generator == "G0" and b.steps > 0
        ][:window]
        without = state.library.copy()
        ghost = without.get(item.id)
        if ghost is not None:
            ghost.status = "retired"
            ghost.active = False
        dl_without = archive_dl(outcomes, without) if outcomes else 0
        dl_with = archive_dl(outcomes, state.library) if outcomes else 0
        delta = dl_without - dl_with
        cost = BIND_COST + term_size(item.definition)
        score = delta - cost
        item.future_dl_gain = float(score)
        contexts = len(item.probation_contexts)
        if score > tau and contexts >= min_ctx:
            item.status = STATUS_ACTIVE
            state.stats.promotions += 1
            events.append(
                StepEvent(
                    "PROMOTE",
                    {
                        "id": item.id,
                        "future_dl_gain": score,
                        "contexts": contexts,
                        "window": len(outcomes),
                    },
                )
            )
            events.append(
                StepEvent(
                    "DISCOVERY",
                    {
                        "id": item.id,
                        "future_dl_gain": score,
                        "contexts": contexts,
                        "natural_future_reuse": item.natural_future_reuse,
                        "heldout_reuse": item.heldout_reuse,
                        "note": "survived future G0 test with multi-context transfer",
                    },
                )
            )
            state.stats.discovery_ticks.append(state.tick)
            state.stats.last_discovery = item.id
            state.stats.last_discovery_tick = state.tick
            display["kind"] = "discovery"
        else:
            if state.library.can_retire(item.id):
                state.library.retire(item.id)
            else:
                item.status = STATUS_PROBATION
                continue
            state.stats.abstractions_rejected += 1
            state.stats.abstractions_retired += 1
            events.append(
                StepEvent(
                    "RETIRE",
                    {
                        "id": item.id,
                        "reason": "failed_probation",
                        "future_dl_gain": score,
                        "contexts": contexts,
                        "tau": tau,
                        "min_contexts": min_ctx,
                    },
                )
            )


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
        state.stats.abstractions_retired += 1
        state.stats.promotions += 1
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
        "active": len(state.library.active_items()),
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
        )
    )
