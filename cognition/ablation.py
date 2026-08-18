"""G0 vs G1(L_T) ablation under an equal future budget.

Freeze the library and archive at tick T. Then explore `budget` more
ticks with G0 only, and independently with G1 using the frozen library.
Neither arm promotes new macros. That isolates whether accumulated
names help future exploration.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

from cognition.abstraction import total_dl
from cognition.evolution import cognitive_step, count_proposals
from cognition.state import CognitiveState
from core.limits import Limits
from core.term import term_size
from storage.objects import content_hash


@dataclass
class ArmResult:
    name: str
    ticks: int
    novel_behaviors: int
    novel_computed: int
    novel_nontrivial: int
    reduction_steps: int
    dl_raw: int
    dl_encoded: int
    transfer_reuse: int
    proposals_evaluated: int
    candidates: int


@dataclass
class AblationReport:
    freeze_tick: int
    budget: int
    macros_at_freeze: int
    g0: ArmResult
    g1: ArmResult


def run_warmup(ticks: int, limits: Limits, seed: int = 0) -> CognitiveState:
    state = CognitiveState(seed=seed)
    state.search.enumerator.max_size = limits.max_generated_size
    for _ in range(ticks):
        cognitive_step(state, limits)
    return state


def run_arm(
    frozen: CognitiveState,
    mode: str,
    budget: int,
    limits: Limits,
) -> ArmResult:
    state = copy.deepcopy(frozen)
    state.search.mode = mode
    freeze_outcomes = set(frozen.archive.behavior_hashes)
    freeze_outcome_nf = {content_hash(b.outcome) for b in frozen.archive.behaviors}
    reuse_before = sum(a.future_reuse for a in frozen.library.active_items())
    steps_before = state.stats.total_reduction_steps

    frozen_limits = Limits(
        max_reductions=limits.max_reductions,
        max_term_size=limits.max_term_size,
        max_depth=limits.max_depth,
        max_generated_size=limits.max_generated_size,
        max_output_size=limits.max_output_size,
        propose_every=10**9,
        retire_every=0,
        checkpoint_every=10**9,
        max_proposals_per_tick=limits.max_proposals_per_tick,
    )

    emitted = 0
    for _ in range(budget):
        result = cognitive_step(state, frozen_limits, allow_promote=False)
        if not result.display.get("exhausted"):
            emitted += 1

    new_behs = [b for b in state.archive.behaviors if b.tick > frozen.tick]
    novel_applied = {content_hash(b.applied) for b in new_behs} - freeze_outcomes
    novel_nf = {content_hash(b.outcome) for b in new_behs} - freeze_outcome_nf
    novel_computed = [b for b in new_behs if b.computed and content_hash(b.applied) in novel_applied]
    novel_nontrivial = [b for b in novel_computed if b.nontrivial]

    new_experience = [
        t
        for b in new_behs
        if b.steps > 0
        for t in ((b.applied, b.outcome) if b.outcome != b.applied else (b.applied,))
    ]
    raw = sum(term_size(t) for t in new_experience) or 0
    encoded = total_dl(new_experience, frozen.library) if new_experience else 0
    reuse_after = sum(a.future_reuse for a in state.library.active_items())

    return ArmResult(
        name=mode,
        ticks=state.tick - frozen.tick,
        novel_behaviors=len(novel_applied | novel_nf),
        novel_computed=len(novel_computed),
        novel_nontrivial=len(novel_nontrivial),
        reduction_steps=state.stats.total_reduction_steps - steps_before,
        dl_raw=raw,
        dl_encoded=encoded,
        transfer_reuse=reuse_after - reuse_before,
        proposals_evaluated=count_proposals(state, limits),
        candidates=emitted,
    )


def run_ablation(
    freeze_tick: int,
    budget: int,
    limits: Limits | None = None,
    seed: int = 0,
    frozen: CognitiveState | None = None,
) -> AblationReport:
    limits = limits or Limits()
    if frozen is None:
        frozen = run_warmup(freeze_tick, limits, seed=seed)
    g0 = run_arm(frozen, "g0", budget, limits)
    g1 = run_arm(frozen, "g1", budget, limits)
    return AblationReport(
        freeze_tick=frozen.tick,
        budget=budget,
        macros_at_freeze=len(frozen.library.active_items()),
        g0=g0,
        g1=g1,
    )


def format_report(report: AblationReport) -> str:
    lines = [
        f"ablation freeze_tick={report.freeze_tick} budget={report.budget} macros={report.macros_at_freeze}",
        "",
        f"{'metric':<28} {'G0':>10} {'G1(L_T)':>10}",
        "-" * 50,
    ]
    rows = [
        ("candidates", report.g0.candidates, report.g1.candidates),
        ("novel behaviors", report.g0.novel_behaviors, report.g1.novel_behaviors),
        ("novel computed", report.g0.novel_computed, report.g1.novel_computed),
        ("novel nontrivial", report.g0.novel_nontrivial, report.g1.novel_nontrivial),
        ("reduction steps", report.g0.reduction_steps, report.g1.reduction_steps),
        ("new-behavior DL raw", report.g0.dl_raw, report.g1.dl_raw),
        ("new-behavior DL encoded", report.g0.dl_encoded, report.g1.dl_encoded),
        ("transfer reuse", report.g0.transfer_reuse, report.g1.transfer_reuse),
        ("proposals evaluated", report.g0.proposals_evaluated, report.g1.proposals_evaluated),
    ]
    for name, a, b in rows:
        lines.append(f"{name:<28} {a:>10} {b:>10}")
    return "\n".join(lines)
