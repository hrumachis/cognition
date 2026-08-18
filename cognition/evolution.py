"""One cognitive tick: generate, reduce, measure, maybe change C.

Self-improvement here means changing cognitive structures (library,
active version pointer), never host Python source.

Candidate states are evaluated before promotion. Rollback restores
the previous library snapshot.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cognition.abstraction import propose, total_dl
from cognition.library import Abstraction
from cognition.state import CognitiveState
from core.limits import MIN_DL_GAIN, Limits
from core.reducer import reduce_term
from core.term import expand_references, pretty, term_size
from storage.objects import content_hash


@dataclass
class StepEvent:
    kind: str
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class StepResult:
    events: list[StepEvent]
    display: dict[str, Any]


def cognitive_step(state: CognitiveState, limits: Limits) -> StepResult:
    state.tick += 1
    state.stats.ticks = state.tick
    events: list[StepEvent] = []

    # G0 stays on the primitive alphabet {S, K}. Putting every new name
    # into the enumerator is an exploration policy and created a wrapper
    # tower (S, S A0001, S A0002, ...) that gamed description length.
    seen = state.archive.seen_keys()
    candidate = state.search.next_candidate(seen)

    display: dict[str, Any] = {
        "tick": state.tick,
        "kind": "tick",
        "exhausted": candidate is None,
    }

    if candidate is None:
        events.append(StepEvent("EXHAUSTED", {"size": state.search.enumerator.size}))
        _maybe_retire(state, limits, events)
        return StepResult(events, display)

    expanded = expand_references(candidate, state.library.lookup)
    predicted = state.predictor.predict(expanded)

    result = reduce_term(expanded, lookup=state.library.lookup, limits=limits)
    outcome = state.outcome_code(result.status, result.term if result.ok else None)
    pred_status = state.predictor.observe(expanded, outcome)

    is_new = state.archive.add(
        term=candidate,
        result=result.term if result.ok else None,
        status=result.status,
        steps=result.steps,
        tick=state.tick,
        max_new_subterms=limits.max_archive_growth_per_cycle,
    )

    state.stats.terms_executed += 1
    state.stats.total_reduction_steps += result.steps
    if is_new:
        state.stats.unique_terms = len(state.archive)
    if result.ok:
        if result.ok and result.term is not None:
            # unique_results is maintained as a count of distinct NF hashes.
            state.stats.unique_results = len(
                {e.result_hash for e in state.archive.entries.values() if e.result_hash}
            )

    compressed = state.library.compress(candidate)
    reused = state.library.reuse_hits(compressed)

    events.append(
        StepEvent(
            "EXECUTE",
            {
                "candidate": pretty(candidate),
                "candidate_hash": content_hash(candidate),
                "candidate_size": term_size(candidate),
                "result": pretty(result.term),
                "result_size": term_size(result.term),
                "status": result.status,
                "reductions": result.steps,
                "predicted": predicted,
                "prediction": pred_status,
                "reused": reused,
                "new": is_new,
            },
        )
    )

    display.update(
        {
            "candidate": pretty(candidate),
            "candidate_size": term_size(candidate),
            "result": pretty(result.term),
            "result_size": term_size(result.term),
            "status": result.status,
            "reductions": result.steps,
            "prediction": pred_status,
            "library_size": len(state.library.alphabet()),
            "archive": len(state.archive),
        }
    )

    _consider_abstractions(state, limits, events, display)
    _maybe_retire(state, limits, events)
    return StepResult(events, display)


def _consider_abstractions(
    state: CognitiveState,
    limits: Limits,
    events: list[StepEvent],
    display: dict[str, Any],
) -> None:
    if len(state.archive) < 2:
        return
    if limits.propose_every > 1 and state.tick % limits.propose_every != 0:
        return
    archive_terms = state.archive.experience_terms()
    proposals = propose(
        library=state.library,
        archive_terms=archive_terms,
        max_proposals=limits.max_proposals_per_tick,
    )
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
        _promote_abstraction(state, prop.term, float(gain), prop.occurrences, events)
        accepted += 1
        display["kind"] = "discovery"

    if accepted:
        display["abstractions"] = len(state.library.items)
        display["active"] = len(state.library.active_items())


def _promote_abstraction(
    state: CognitiveState,
    definition: Term,
    gain: float,
    occurrences: int,
    events: list[StepEvent],
) -> None:
    parent_version = state.version
    previous = state.library.copy()
    name = state.library.allocate_id()
    abstr = Abstraction(
        id=name,
        definition=definition,
        parents=state.library.parents_of(definition),
        discovery_tick=state.tick,
        discovery_context=f"compression@tick{state.tick}",
        dl_gain=gain,
        reuse_count=occurrences,
        helped=occurrences,
        active=True,
    )
    # Evaluate candidate library before committing the pointer.
    candidate_lib = previous.copy()
    candidate_lib.next_serial = state.library.next_serial
    candidate_lib.add(abstr)
    old_dl = total_dl(state.archive.experience_terms(), previous)
    new_dl = total_dl(state.archive.experience_terms(), candidate_lib)
    if old_dl - new_dl < MIN_DL_GAIN:
        # Should be rare (exact_gain already checked); treat as reject.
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

    # Promote: pointer change to the new library.
    state.library = candidate_lib
    state.version += 1
    state.stats.promotions += 1
    state.stats.abstractions_accepted += 1
    state.stats.discovery_ticks.append(state.tick)
    state.stats.last_discovery = name
    state.stats.last_discovery_tick = state.tick
    state.history.append(
        state.history[-1].__class__(
            version=state.version,
            tick=state.tick,
            parent=parent_version,
            reason=f"accept:{name}",
            library_ids=state.library.active_names(),
        )
    )
    state.library_snapshots[state.version] = state.library.copy()

    raw = state.archive.raw_size
    encoded = total_dl(state.archive.experience_terms(), state.library)
    events.append(
        StepEvent(
            "DISCOVERY",
            {
                "id": name,
                "definition": pretty(definition),
                "definition_size": term_size(definition),
                "archive_saving": int(gain),
                "reuse_opportunities": occurrences,
                "accepted": True,
                "old_dl": old_dl,
                "new_dl": new_dl,
                "encoded_size": encoded,
                "raw_size": raw,
                "parents": list(abstr.parents),
                "depth": state.library.depth_of(name),
            },
        )
    )
    events.append(
        StepEvent(
            "PROMOTE",
            {
                "version": state.version,
                "parent": parent_version,
                "reason": f"accept:{name}",
            },
        )
    )
    if state.library.depth_of(name) >= 2:
        events.append(
            StepEvent(
                "META",
                {
                    "id": name,
                    "parents": list(abstr.parents),
                    "depth": state.library.depth_of(name),
                    "note": "abstraction depends on earlier abstraction",
                },
            )
        )


def rollback(state: CognitiveState, reason: str) -> bool:
    """Restore the previous version's library. History is kept."""
    if state.version <= 0:
        return False
    current = state.history[-1]
    parent_id = current.parent
    if parent_id is None or parent_id not in state.library_snapshots:
        return False
    state.library = state.library_snapshots[parent_id].copy()
    state.version = parent_id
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
    # Least-reused, oldest first. Never destroy history.
    candidate = sorted(active, key=lambda a: (a.reuse_count, a.discovery_tick, a.id))[0]
    if candidate.reuse_count > 0 and (state.tick - candidate.discovery_tick) < limits.retire_every:
        return
    trial = state.library.copy()
    trial.retire(candidate.id)
    old_dl = total_dl(state.archive.experience_terms(), state.library)
    new_dl = total_dl(state.archive.experience_terms(), trial)
    if new_dl < old_dl:
        parent = state.version
        state.library = trial
        state.version += 1
        state.stats.abstractions_retired += 1
        state.stats.promotions += 1
        state.library_snapshots[state.version] = state.library.copy()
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
                    "reuse_count": candidate.reuse_count,
                },
            )
        )


def library_status_payload(state: CognitiveState) -> dict[str, Any]:
    experience = state.archive.experience_terms()
    raw = sum(term_size(t) for t in experience) or 1
    encoded = total_dl(experience, state.library)
    return {
        "abstractions": len(state.library.items),
        "active": len(state.library.active_items()),
        "archive_raw_size": raw,
        "encoded_size": encoded,
        "compression": round(raw / max(encoded, 1), 4),
        "max_depth": state.library.max_depth(),
        "version": state.version,
    }
